import static com.tngtech.archunit.core.domain.JavaClass.Predicates.resideInAnyPackage;
import static com.tngtech.archunit.lang.syntax.ArchRuleDefinition.noClasses;
import static com.tngtech.archunit.lang.syntax.ArchRuleDefinition.noMethods;
import static com.tngtech.archunit.library.GeneralCodingRules.NO_CLASSES_SHOULD_THROW_GENERIC_EXCEPTIONS;
import static com.tngtech.archunit.library.GeneralCodingRules.NO_CLASSES_SHOULD_USE_FIELD_INJECTION;
import static com.tngtech.archunit.library.dependencies.SlicesRuleDefinition.slices;

import com.tngtech.archunit.base.DescribedPredicate;
import com.tngtech.archunit.core.domain.JavaClass;
import com.tngtech.archunit.core.domain.JavaClasses;
import com.tngtech.archunit.core.importer.ClassFileImporter;
import com.tngtech.archunit.lang.ArchRule;
import java.io.Writer;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.TreeSet;
import javax.xml.stream.XMLOutputFactory;
import javax.xml.stream.XMLStreamException;
import javax.xml.stream.XMLStreamWriter;

/**
 * As regras de arquitetura comuns a todo projeto Java da esteira, lidas no código compilado. Só relata: quem reprova é o conferir.py.
 *
 * <p>Tudo é regra de negócio, menos a classe *Application da raiz e os pacotes de BORDAS. Assim o projeto não declara nada, e
 * pacote novo já nasce cobrado: para usar web, banco ou framework, a classe precisa ir para uma borda.
 *
 * <p>Uso: java -cp archunit.jar:slf4j-api.jar Arquitetura.java [pasta das classes] [relatório]
 */
class Arquitetura {

    /** Nome de pacote, em qualquer nível abaixo da raiz do projeto. */
    private static final Set<String> BORDAS = Set.of("web", "banco", "fila", "arquivo", "integracao", "comando", "config");

    private static final String[] WEB_BANCO_E_FRAMEWORK = {
        // framework
        "org.springframework..", "jakarta..", "javax.inject..", "javax.annotation..", "javax.enterprise..", "javax.ejb..",
        "io.quarkus..", "io.micronaut..", "com.google.inject..",
        // web
        "javax.servlet..", "javax.ws.rs..", "java.net.http..", "com.sun.net.httpserver..", "org.apache.http..", "org.apache.hc..",
        "okhttp3..", "retrofit2..", "feign..", "io.netty..", "org.thymeleaf..", "com.fasterxml.jackson..", "tools.jackson..", "com.google.gson..",
        // banco
        "java.sql..", "javax.sql..", "javax.persistence..", "org.hibernate..", "org.jooq..", "org.jdbi..", "org.apache.ibatis..",
        "com.querydsl..", "com.zaxxer.hikari..", "org.flywaydb..", "liquibase..", "org.postgresql..", "com.mysql..", "org.h2..",
        "org.sqlite..", "com.mongodb..", "org.bson..", "redis.clients..", "io.lettuce..",
        // fila
        "javax.jms..", "org.apache.kafka..", "com.rabbitmq..",
    };

    private static final List<String> INJECAO =
            List.of("org.springframework.beans.factory.annotation.Autowired", "jakarta.inject.Inject", "javax.inject.Inject");

    private final JavaClasses classes;
    private final String base;

    private Arquitetura(JavaClasses classes) {
        this.classes = classes;
        this.base = pacoteEmComum(classes);
    }

    public static void main(String[] args) throws Exception {
        new Arquitetura(new ClassFileImporter().importPath(Path.of(args[0]))).relatar(Path.of(args[1]));
    }

    private Map<String, ArchRule> regras() {
        DescribedPredicate<JavaClass> negocio = DescribedPredicate.describe("são regra de negócio", this::ehNegocio);
        DescribedPredicate<JavaClass> borda = DescribedPredicate.describe("são borda", c -> doProjeto(c) && !ehNegocio(c));
        Map<String, ArchRule> regras = new LinkedHashMap<>();
        regras.put("regra de negócio usa web, banco ou framework",
                noClasses().that(negocio).should().dependOnClassesThat(resideInAnyPackage(WEB_BANCO_E_FRAMEWORK)));
        regras.put("regra de negócio usa uma borda", noClasses().that(negocio).should().dependOnClassesThat(borda));
        regras.put("pacotes em círculo", slices().matching(base + ".(*)..").should().beFreeOfCycles());
        regras.put("injeção fora do construtor (atributo)", NO_CLASSES_SHOULD_USE_FIELD_INJECTION);
        for (String anotacao : INJECAO) {
            regras.put("injeção fora do construtor (método, " + anotacao + ")", noMethods().should().beAnnotatedWith(anotacao));
        }
        regras.put("exceção genérica", NO_CLASSES_SHOULD_THROW_GENERIC_EXCEPTIONS);
        return regras;
    }

    private boolean doProjeto(JavaClass classe) {
        return classes.contain(classe.getName());
    }

    private boolean ehNegocio(JavaClass classe) {
        if (!doProjeto(classe)) {
            return false;
        }
        String pacote = classe.getPackageName();
        if (pacote.equals(base)) {
            return !principal(classe).endsWith("Application");
        }
        return List.of(pacote.substring(base.length() + 1).split("\\.")).stream().noneMatch(BORDAS::contains);
    }

    /** Nome da classe de fora, para a interna seguir a mesma regra. */
    private static String principal(JavaClass classe) {
        return classe.getName().split("\\$", 2)[0];
    }

    private static String pacoteEmComum(JavaClasses classes) {
        String comum = null;
        for (JavaClass classe : classes) {
            String pacote = classe.getPackageName();
            while (comum != null && !(pacote + ".").startsWith(comum + ".")) {
                comum = comum.contains(".") ? comum.substring(0, comum.lastIndexOf('.')) : "";
                if (comum.isEmpty()) {
                    throw new IllegalStateException("as classes não têm um pacote raiz em comum");
                }
            }
            comum = comum == null ? pacote : comum;
        }
        if (comum == null || comum.isEmpty()) {
            throw new IllegalStateException("nenhuma classe compilada, ou classe sem pacote");
        }
        return comum;
    }

    private void relatar(Path arquivo) throws Exception {
        try (Writer saida = Files.newBufferedWriter(arquivo)) {
            XMLStreamWriter xml = XMLOutputFactory.newInstance().createXMLStreamWriter(saida);
            xml.writeStartDocument();
            xml.writeStartElement("arquitetura");
            // O juiz cruza esta lista com os fontes: classe que não chegou aqui não foi olhada.
            Set<String> olhadas = new TreeSet<>();
            classes.forEach(c -> olhadas.add(principal(c)));
            for (String nome : olhadas) {
                xml.writeEmptyElement("classe");
                xml.writeAttribute("nome", nome);
            }
            for (Map.Entry<String, ArchRule> regra : regras().entrySet()) {
                for (String texto : regra.getValue().allowEmptyShould(true).evaluate(classes).getFailureReport().getDetails()) {
                    escreverViolacao(xml, regra.getKey(), texto);
                }
            }
            xml.writeEndElement();
            xml.writeEndDocument();
        }
    }

    private static void escreverViolacao(XMLStreamWriter xml, String regra, String texto) throws XMLStreamException {
        System.out.println(regra + ": " + texto);
        xml.writeEmptyElement("violacao");
        xml.writeAttribute("regra", regra);
        xml.writeAttribute("texto", texto);
    }
}

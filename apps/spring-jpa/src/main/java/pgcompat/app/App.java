package pgcompat.app;

import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.Statement;

import javax.sql.DataSource;

import jakarta.persistence.EntityManagerFactory;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Primary;
import org.springframework.data.jpa.repository.config.EnableJpaRepositories;
import org.springframework.jdbc.datasource.DataSourceTransactionManager;
import org.springframework.jdbc.support.JdbcTransactionManager;
import org.springframework.orm.jpa.JpaTransactionManager;
import org.springframework.resilience.annotation.EnableResilientMethods;

/**
 * Runs one scenario and exits:  java -jar spring-jpa.jar <scenario>
 * Before Spring starts, drops this app's own tables by name (never Flyway clean), so Flyway
 * migrates from scratch on every run. Connection values come from JDBC_URL / DB_USER / DB_PASS.
 */
@SpringBootApplication
@EnableResilientMethods
@EnableJpaRepositories(considerNestedRepositories = true)
public class App {

    public static void main(String[] args) throws Exception {
        try (Connection c = DriverManager.getConnection(System.getenv("JDBC_URL"), System.getenv("DB_USER"),
                System.getenv("DB_PASS") == null ? "" : System.getenv("DB_PASS"));
             Statement st = c.createStatement()) {
            for (String s : new String[] {
                "DROP TABLE IF EXISTS r2app_flyway_history",
                "DROP TABLE IF EXISTS r2app_task",
                "DROP TABLE IF EXISTS r2app_member",
                "DROP TABLE IF EXISTS r2app_account",
                "DROP TYPE IF EXISTS r2app_priority",
            }) {
                st.execute(s);
            }
        }
        System.out.println("reset: dropped r2app_* tables and type");
        int code = SpringApplication.exit(SpringApplication.run(App.class, args));
        System.exit(code);
    }

    /** JPA transactions (the default for @Transactional and TransactionTemplate). */
    @Bean
    @Primary
    JpaTransactionManager transactionManager(EntityManagerFactory emf) {
        return new JpaTransactionManager(emf);
    }

    /**
     * Plain JDBC transactions, to see the commit path without JPA. This is the class Spring Boot 4.2
     * auto-configures for a JDBC-only application (results/tools/spring-boot-jdbc-4.2.0_txmanager_javap.txt).
     */
    @Bean
    JdbcTransactionManager jdbcTx(DataSource ds) {
        return new JdbcTransactionManager(ds);
    }

    /** The older class, still common in hand-written configuration. */
    @Bean
    DataSourceTransactionManager dsTx(DataSource ds) {
        return new DataSourceTransactionManager(ds);
    }
}

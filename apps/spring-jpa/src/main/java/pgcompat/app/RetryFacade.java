package pgcompat.app;

import org.springframework.dao.ConcurrencyFailureException;
import org.springframework.resilience.annotation.Retryable;
import org.springframework.stereotype.Service;

/**
 * Retries around the transactional service, outside its transaction, as applications usually do.
 * The retry is narrowed to ConcurrencyFailureException, the Spring type for 40001 / 40P01 style failures.
 */
@Service
public class RetryFacade {
    final TxService tx;

    RetryFacade(TxService tx) {
        this.tx = tx;
    }

    @Retryable(includes = ConcurrencyFailureException.class, maxRetries = 2, delay = 100)
    public void debitJpa() {
        tx.debitJpa();
    }

    @Retryable(includes = ConcurrencyFailureException.class, maxRetries = 2, delay = 100)
    public void debitJdbc() {
        tx.debitJdbc();
    }

    @Retryable(includes = ConcurrencyFailureException.class, maxRetries = 2, delay = 100)
    public void debitDs() {
        tx.debitDs();
    }
}

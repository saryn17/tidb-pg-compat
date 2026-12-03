package pgcompat.app;

import java.sql.SQLException;

import org.postgresql.util.PSQLException;
import org.springframework.dao.ConcurrencyFailureException;
import org.springframework.dao.DataIntegrityViolationException;
import org.springframework.dao.DuplicateKeyException;
import org.springframework.dao.OptimisticLockingFailureException;
import org.springframework.dao.PessimisticLockingFailureException;
import org.springframework.dao.TransientDataAccessException;

/** Prints an exception the way an application would look at it. */
final class Show {
    private Show() {
    }

    static String firstLine(String s) {
        if (s == null) {
            return "(null)";
        }
        int i = s.indexOf('\n');
        return i < 0 ? s : s.substring(0, i);
    }

    static void chain(String label, Throwable t) {
        System.out.println(label);
        System.out.println("    Spring types: ConcurrencyFailure=" + (t instanceof ConcurrencyFailureException)
            + " TransientDataAccess=" + (t instanceof TransientDataAccessException)
            + " OptimisticLocking=" + (t instanceof OptimisticLockingFailureException)
            + " PessimisticLocking=" + (t instanceof PessimisticLockingFailureException)
            + " DataIntegrityViolation=" + (t instanceof DataIntegrityViolationException)
            + " DuplicateKey=" + (t instanceof DuplicateKeyException));
        int depth = 0;
        for (Throwable c = t; c != null && depth < 8; c = c.getCause(), depth++) {
            StringBuilder extra = new StringBuilder();
            if (c instanceof SQLException s) {
                extra.append(" [SQLState ").append(s.getSQLState()).append(']');
            }
            if (c instanceof org.hibernate.exception.ConstraintViolationException h) {
                extra.append(" [getConstraintName() ").append(h.getConstraintName())
                    .append(", getKind() ").append(h.getKind()).append(']');
            }
            if (c instanceof PSQLException p && p.getServerErrorMessage() != null) {
                extra.append(" [ServerErrorMessage.getConstraint() ")
                    .append(p.getServerErrorMessage().getConstraint()).append(']');
            }
            System.out.println("    " + "  ".repeat(depth) + c.getClass().getName() + extra + ": " + firstLine(c.getMessage()));
        }
    }
}

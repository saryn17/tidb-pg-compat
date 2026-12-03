package pgcompat.app;

import org.springframework.data.jpa.repository.JpaRepository;

public final class Repos {
    private Repos() {
    }

    public interface AccountRepo extends JpaRepository<Account, Long> {
    }

    public interface MemberRepo extends JpaRepository<Member, Long> {
    }
}

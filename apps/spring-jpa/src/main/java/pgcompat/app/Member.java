package pgcompat.app;

import jakarta.persistence.Entity;
import jakarta.persistence.Id;
import jakarta.persistence.Table;

@Entity
@Table(name = "r2app_member")
public class Member {
    @Id
    private Long id;
    private String email;
    private String nickname;
    private Integer age;

    protected Member() {
    }

    public Member(long id, String email, String nickname, Integer age) {
        this.id = id;
        this.email = email;
        this.nickname = nickname;
        this.age = age;
    }

    public Long getId() { return id; }
}

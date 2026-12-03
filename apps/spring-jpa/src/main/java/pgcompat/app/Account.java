package pgcompat.app;

import jakarta.persistence.Entity;
import jakarta.persistence.Id;
import jakarta.persistence.Table;
import jakarta.persistence.Version;

@Entity
@Table(name = "r2app_account")
public class Account {
    @Id
    private Long id;
    private String owner;
    private long balance;
    @Version
    private long version;

    public Long getId() { return id; }
    public long getBalance() { return balance; }
    public void setBalance(long balance) { this.balance = balance; }
    public long getVersion() { return version; }
    public String getOwner() { return owner; }
}

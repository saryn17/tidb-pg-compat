# PostgreSQL vs. PostgreSQL-compatible TiDB Cloud Starter

**English** | [日本語](README.ja.md)

I ran the same SQL and Java code on PostgreSQL and on TiDB Cloud Starter with PostgreSQL compatibility, and recorded where the results differ. Each finding links to the raw log it comes from.

Each document also has a Japanese version (`*.ja.md`). The logs in `results/` are raw psql and Java output. The comments in the SQL scripts are in Japanese, and psql echoes them into the logs, so the log excerpts in the result pages contain some Japanese. A few tests also use Japanese strings as data.

## What was tested

| Item | Details |
|---|---|
| TiDB | TiDB Cloud Starter with PostgreSQL compatibility (public preview), AWS us-east-1, build `20261201-0dbe462` |
| PostgreSQL | 17.12 and 18.7 (Docker) |
| Aurora DSQL | Round 5 only, for comparison. A single-Region cluster in AWS us-east-1 (`version()` reports PostgreSQL 16) |
| Clients | psql 17.12, pgJDBC 42.7.15 (JDK 21), Spring Boot 4.2.0 |
| Dates | 2026-12-03 to 2026-12-07 |

As a rule, each TiDB experiment was run 3 times (the result pages note the few that were run once).

## Start here

| File | Contents |
|---|---|
| [FINDINGS.md](FINDINGS.md) | All differences, with severity, what the official docs say, and a link to the log |
| [PRACTICAL-SCENARIOS.md](PRACTICAL-SCENARIOS.md) | What changes for an application, scenario by scenario |
| [RESULTS.md](RESULTS.md), [ROUND2](ROUND2-RESULTS.md), [ROUND3](ROUND3-RESULTS.md), [ROUND4](ROUND4-RESULTS.md) | PostgreSQL and TiDB output side by side. Round 2 has a contents page and 7 pages, the other rounds one page each |
| [ROUND5](ROUND5-RESULTS.md) | The steps of findings No. 11 and No. 12 run on Aurora DSQL, next to PostgreSQL 17 and TiDB |
| [ROUND6](ROUND6-RESULTS.md) | Findings No. 2, 6, 7, 45 and 46 measured again with the JVM in UTC (in psql, with the session in UTC) |
| [AUDIT-LOG.md](AUDIT-LOG.md) | How the verification was done, and the response to each audit finding |

## Main findings

The five differences most likely to hurt an application, from "Five findings to watch in practice" in [FINDINGS.md](FINDINGS.md).

1. A `timestamptz` input without an offset is stored as UTC, whatever the session TimeZone. In an Asia/Tokyo session, `'2026-12-03 12:00:00'` is stored as 21:00 in Tokyo. There is no error. (No. 2)
2. Converting `timestamptz` to `timestamp` gives the time in UTC. A `timestamp` column with `DEFAULT CURRENT_TIMESTAMP` gets a time 9 hours behind Tokyo, even in an Asia/Tokyo session. (No. 45)
3. `SERIALIZABLE` runs as `REPEATABLE READ`, so in a write skew both transactions commit. The downgrade is documented. In JDBC its warning does not raise an exception. (No. 1)
4. ENUM comparisons follow the label text, not the declared order. `WHERE p >= 'medium'` misses `high`. (No. 4)
5. Converting `timestamptz` to text (`::text`, `||`, `concat()`) gives the UTC time without an offset. (No. 6)

With both the JVM and the session in UTC, No. 2, 7 and 45 showed no difference; the offset difference of No. 6 remained, and so did No. 46 on a connection without `stringtype=unspecified` ([ROUND6-RESULTS.md](ROUND6-RESULTS.md)).

FINDINGS.md lists 46 differences. By severity: S 4, A 7, B 11, C 11, D 13. The severity levels are this project's own classification, defined in "How to read" in FINDINGS.md. The counts are numbers of differences found, not a compatibility rate.

## Folders

| Folder | Contents |
|---|---|
| `results/` | Raw logs in `pg17/`, `pg18/`, `tidb/` and `dsql/` (round 5). Host, user, password or auth token, and IPv4 strings are replaced with `<redacted>` and `<ip>`. `tools/` holds `javap` output of the driver JARs |
| `sql/` | psql scripts |
| `java/` | Single-file JDBC programs |
| `apps/spring-jpa/` | Spring Boot + JPA + Flyway app |
| `harness/` | Runners for psql, multi-session scenarios, Java, Spring and pg_dump |
| `tools/` | Scripts that build the result pages from the logs and check them |

<details>
<summary>Run it yourself</summary>

You need Docker, Python 3 and a TiDB Cloud Starter cluster with PostgreSQL compatibility. Run the commands from the repository root.

1. Start PostgreSQL.

   ```sh
   docker network create pgcompat
   docker run -d --name pgcompat-pg17 --network pgcompat -e POSTGRES_HOST_AUTH_METHOD=trust postgres:17.12
   docker run -d --name pgcompat-pg18 --network pgcompat -e POSTGRES_HOST_AUTH_METHOD=trust postgres:18.7
   ```

2. Put the TiDB connection values in `.env` at the repository root. Git ignores this file.

   ```sh
   TIDBPG_HOST=<host>
   TIDBPG_USER=<user>
   TIDBPG_PASSWORD=<password>
   # optional: TIDBPG_PORT (default 5432), TIDBPG_DATABASE (default postgres)
   # optional: PGCOMPAT_CA_BUNDLE (a CA certificate file; by default the first one found from the list in harness/common.py)
   # round 5 only: DSQLPG_HOST, DSQLPG_REGION and DSQLPG_AWS_PROFILE (an AWS CLI profile that is allowed dsql:DbConnectAdmin)
   ```

3. Run a script. The log is saved in `results/<target>/`.

   ```sh
   python -I harness/run_single.py pg17 sql/r2_probe_tz.sql
   python -I harness/run_single.py tidb sql/r2_probe_tz.sql
   ```

   The other runners show their usage at the top of each file in `harness/`.

To rebuild the result pages from the logs (no database needed):

```sh
python -I -X utf8 tools/gen_results.py . tools/RESULTS.en.tpl.md RESULTS.md
python -I -X utf8 tools/gen_r2.py . tools/ROUND2.en.tpl.md ROUND2-RESULTS.md
for i in 1 2 3 4 5 6 7; do python -I -X utf8 tools/gen_r2.py . tools/ROUND2-$i.en.tpl.md ROUND2-RESULTS-$i.md; done
python -I -X utf8 tools/gen_r2.py . tools/ROUND3.en.tpl.md ROUND3-RESULTS.md
python -I -X utf8 tools/gen_r2.py . tools/ROUND4.en.tpl.md ROUND4-RESULTS.md
python -I -X utf8 tools/gen_r2.py . tools/ROUND5.en.tpl.md ROUND5-RESULTS.md
python -I -X utf8 tools/gen_r2.py . tools/ROUND6.en.tpl.md ROUND6-RESULTS.md
python -I -X utf8 tools/gen_results.py . tools/RESULTS.tpl.md RESULTS.ja.md
python -I -X utf8 tools/gen_r2.py . tools/ROUND2.tpl.md ROUND2-RESULTS.ja.md
for i in 1 2 3 4 5 6 7; do python -I -X utf8 tools/gen_r2.py . tools/ROUND2-$i.tpl.md ROUND2-RESULTS-$i.ja.md; done
python -I -X utf8 tools/gen_r2.py . tools/ROUND3.tpl.md ROUND3-RESULTS.ja.md
python -I -X utf8 tools/gen_r2.py . tools/ROUND4.tpl.md ROUND4-RESULTS.ja.md
python -I -X utf8 tools/gen_r2.py . tools/ROUND5.tpl.md ROUND5-RESULTS.ja.md
python -I -X utf8 tools/gen_r2.py . tools/ROUND6.tpl.md ROUND6-RESULTS.ja.md
python -I -X utf8 tools/selftest_gen.py
```

The rebuilt pages are identical to the ones in the repository. The self-test compares bytes, so on Windows clone with `git clone -c core.autocrlf=false`.

</details>

## Notes

- This is independent testing. It is not affiliated with or reviewed by PingCAP.
- The results are for one build of a public preview. Later builds may behave differently.
- The report drafts (`reports/`), the round 2 plan (PLAN.md) and the notes that compare the official docs with the results (FACTCHECK.md) are not published. Some documents mention them by name, but none links to them.

## License

- Code (`harness/`, `tools/`, `java/`, `apps/`, `sql/`): MIT License. See [LICENSE](LICENSE).
- Documents (the `*.md` files, including the page templates in `tools/`) and logs (`results/`): CC BY 4.0. See [LICENSE-docs](LICENSE-docs).
- The javap output of third-party JAR files in `results/tools/` (pgJDBC, Flyway, Spring Boot) is not under CC BY 4.0. Each file follows the license of its library: the BSD 2-Clause License for pgJDBC, and the Apache License 2.0 for Flyway and Spring Boot. [LICENSE-docs](LICENSE-docs) lists the files.
- Text by third parties quoted in the documents (such as passages from the AWS and PingCAP documentation) is not under CC BY 4.0. Its copyright stays with each copyright holder.

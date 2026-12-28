# Security and data handling

## Reporting a vulnerability

Use **Report a vulnerability** on the [repository security page](https://github.com/alebgl77/benchflip/security) if GitHub offers it. If the private form is unavailable, open a [request for a private channel](https://github.com/alebgl77/benchflip/issues/new?title=Private%20reporting%20channel%20requested) with only that title and a safe way to arrange contact. Wait for a private channel before describing the issue.

Send the affected commit, runtime, operating system, expected behavior, observed impact and a minimal synthetic example privately. Keep exploit details, private reports, credentials and real task rows out of public issues, logs and pull requests.

Use the current `main` revision for fixes. No older maintenance branch, incident response deadline or external security certification is claimed. Ordinary calculation disagreements on invented public data belong in the [replication form](https://github.com/alebgl77/benchflip/issues/new?template=replication.yml).

## Before sharing a review

- Run a trusted, pinned checkout locally. Keep raw scores and intermediate files in a private workspace. Review the code before running contributions on sensitive data.
- The reviewer sees system labels, group labels, sizes, pass counts, the budget and any supplied answers. Names themselves may be confidential. Singleton groups and extreme counts can reveal individual outcomes. Combining multiple releases can disclose more.
- `publish` creates a file locally. It does not send anything. Check files, generated reports, command output and job logs before sharing them.
- Use the checker to verify implications. Separately verify provenance, the agreed policy, roster completeness and grading. Reconcile the final packet against the original CSV on the owner's side.
- Treat external inputs as untrusted. Apply local limits on memory, input size and runtime. Use a trusted copy of the offline reader and import data into it.

See the [integration guide](INTEGRATION.md) for what crosses the owner–reviewer boundary and the [method](review/METHOD.md) for model assumptions.

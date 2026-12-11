# Service and org security on Salesforce · NovaTech

[![CI](https://github.com/amaral-code/crm-service-cloud-security/actions/workflows/ci.yml/badge.svg)](https://github.com/amaral-code/crm-service-cloud-security/actions/workflows/ci.yml) [![Release](https://github.com/amaral-code/crm-service-cloud-security/actions/workflows/release.yml/badge.svg)](https://github.com/amaral-code/crm-service-cloud-security/actions/workflows/release.yml) [![Versão](https://img.shields.io/github/v/release/amaral-code/crm-service-cloud-security)](https://github.com/amaral-code/crm-service-cloud-security/releases)

[Português](README.md)

**NovaTech's service module and org security on Salesforce, as code and checked in the org itself.** Queues, SLA, escalation and a satisfaction survey for support; private OWD, roles, least-privilege profiles and permission sets for Sales, Support and Leadership. A question matrix and a full sweep ask the org who reads, edits and deletes what.

## Explain it in 1 minute

1. **Problem:** urgent cases took longer than low-priority ones (only 30.2% within the 8 h SLA), and everyone saw everything: reps opened each other's deals, support saw what each customer pays.
2. **Decision:** private OWD opened only by role or a named sharing rule; minimal profiles (19 or 20 system permissions vs 50) with fields in permission sets; the priority queue **before** case type; no Omni-Channel or Entitlements, which are licences for a team of 6.
3. **Engineering:** versioned metadata, 60+ org-free tests, and two read-only checks: the **matrix** (34 questions with expected answers, exits 1 on any mismatch) and the **sweep** (everything 5 people can do on 8 objects, so a diff shows what nobody asked about).
4. **Proof:** **34 of 34** access questions hold in the org; escalation was observed happening on its own 33 minutes after a case opened.
5. **What went wrong:** Salesforce permissions **only add up**. The profile said reps only read subscriptions, but a permission set from project 02 added edit and delete, so **reps could change the MRR they are measured by**, the dates that trigger the stalled-deal alert, the migration key and the inputs of the lead score. Agents could backdate a case's opening and turn a breached SLA into a met one.

**Findings** (matrix 23 of 34 on 2026-12-10, **34 of 34** after the fix was deployed): the subscription became read-only for reps; 10 fields (migration key, stage-entry date, stalled-alert mark, score inputs) became read-only for reps, while the Flows that maintain them run in system context; opening, closing and the migration key became read-only for agents; leadership now gets project 14's score read set when it exists in the org. Earlier: REST re-runs case assignment on update unless `Sforce-Auto-Assign: false`; retrieving rule containers pulled the org's sample rules with the admin's e-mail; reports rounded averages to the field's scale; Salesforce silently enables 2 permissions on every profile. Continuous deployment never ran: the `SF_AUTH_URL` secret was never created, and the job skipped while showing success.

**Service baseline**, 2,133 cases loaded with zero failures: SLA met in 30.2% (urgent) to 97.0% (low); average rating 3.49.

## Limits

one shared Developer Edition org with no sandbox, so another repo's deploy can open access, and only running the matrix and sweep catches it (CI has no org); the sweep covers 5 people and 8 objects; SLA counts wall-clock hours; the sales director can create and edit quotes (project 30's approval) and the CEO cannot see quotes; Flows writing read-only fields depend on running in system context.

Decisions and rejected alternatives: [`docs/decisoes.md`](docs/decisoes.md). Runbook: [`docs/runbook.md`](docs/runbook.md) (both in Portuguese).

## License

MIT

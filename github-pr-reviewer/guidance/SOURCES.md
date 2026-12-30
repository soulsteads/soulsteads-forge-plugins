# Reviewer skill sources

These five text-only adaptations were rewritten for a read-only Forge review
packet. They omit upstream commands, agent delegation, system configuration
and write permissions. Changes to guidance go through plugin review and rebuild.
The source links identify the revisions used for each adaptation.

| Adaptation | Source | License |
| --- | --- | --- |
| [code-review](code-review.md) | [getsentry/skills at 6bc9c0e69](https://github.com/getsentry/skills/blob/6bc9c0e69772c3511c424a063e78f396566927dd/skills/code-review/SKILL.md) | Apache-2.0 |
| [dbos-rust](dbos-rust.md) | [dbos-inc/agent-skills at bbb3ca0c2](https://github.com/dbos-inc/agent-skills/blob/bbb3ca0c2c96355c3fb2c22e77f16867ae223431/skills/dbos-rust/SKILL.md) | MIT |
| [rust-best-practices](rust-best-practices.md) | [apollographql/skills at 7bb647573](https://github.com/apollographql/skills/blob/7bb6475737811c4e20d6cee177d582b091ad44e0/skills/rust-best-practices/SKILL.md) | MIT |
| [supabase-postgres-best-practices](supabase-postgres-best-practices.md) | [supabase/agent-skills at c9be0e931](https://github.com/supabase/agent-skills/blob/c9be0e931b7930f7d02126d04774d904c381e7d7/skills/supabase-postgres-best-practices/SKILL.md) | MIT |
| [receiving-code-review](receiving-code-review.md) | [obra/superpowers at 522986dab](https://github.com/obra/superpowers/blob/522986dabe61efd8bee711a6ffe30df679cf6195/skills/receiving-code-review/SKILL.md) | MIT |

The DBOS rules target the Rust 0.6 series used by Forge v0.5.1. The PostgreSQL
rules are portable across hosts. The additional checks for silent failures
and missing tests were written for this plugin. No Claude plugin is required.

The source distribution includes the [Apache license](../../LICENSE) for
the Sentry adaptation and [MIT notices](LICENSE-MIT.txt) for the other four
adaptations. The executable archive carries both licenses and this attribution.

# Engineering skill sources used in implementation

These public GitHub skills were **directly retrieved and reviewed** through the connected GitHub repository, not installed as agent plugins and not copied into the distributed source:

| GitHub skill (obra/superpowers) | Inspected blob SHA | How applied |
|---|---|---|
| [Writing plans](https://github.com/obra/superpowers/blob/main/skills/writing-plans/SKILL.md) | `4cf0275d88d67aa4ef09f4bbca9970ed6ff74a00` | Filed the implementation plan in `docs/plans` and mapped each module to a testable outcome |
| [Test-driven development](https://github.com/obra/superpowers/blob/main/skills/test-driven-development/SKILL.md) | `46838cc9e893c06259e3bdad0fc2425b36242f15` | New module tests were run and observed failing before implementation |
| [Systematic debugging](https://github.com/obra/superpowers/blob/main/skills/systematic-debugging/SKILL.md) | `62fc752aaef59a8bbed5d305f4cadc60f8ae07ed` | Fixed CLI shell test command issue and preserved old/new HTML builder compatibility after root-cause investigation |
| [Verification before completion](https://github.com/obra/superpowers/blob/main/skills/verification-before-completion/SKILL.md) | `7d45333cc4a49c57a80df6c1fe2fa777a207afbc` | Full test suite, simulated browser UI tests, local HTTP smoke and clean archive verification before completion claims |

The skills provide engineering process guidance, not special compute, autonomy, user permission, access rights or guaranteed quality. All distributed source modules were authored as project code; no external agent's arbitrary code is bundled or executed.

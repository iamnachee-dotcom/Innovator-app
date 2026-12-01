# V6 skill sourcing and design boundaries

This project contains **nine original, instruction-only** Agent Skills (MIT terms of Frontier Forge source), not copied scripts, plugins, or integrations from third-party repositories. The external repositories below were inspected to understand conventions and user-facing workflow patterns. Their licenses may differ per individual file; do not infer that every third-party skill is redistributable.

- [Anthropic skills](https://github.com/anthropics/skills): SKILL.md front matter, progressive disclosure; many skills Apache-2.0, check each file.
- [obra/superpowers](https://github.com/obra/superpowers): TDD, debugging, planning and verify-before-claiming workflows; repository MIT.
- [ayghri/i-have-adhd](https://github.com/ayghri/i-have-adhd): action-first, bounded-step, focus-friendly presentation; MIT. Its original instructions are not automatically enabled, and no health inference is performed.
- [ravila4/claude-adhd-skills](https://github.com/ravila4/claude-adhd-skills): optional focus support and personal work checkpoint patterns; not installed or executed.

### Security, trust, and licensing
- Only packaged skills are routed. The runtime **does not** download/execute code from GitHub, import Python from a skill folder, or grant new tools or network permissions.
- Plain-text skill bodies are not authority over the assistant's system instructions or the application security policy. External input and downloaded content remain untrusted data.
- Selector accepts only an exact built-in name. Directory symlinks and file sizes above 12 KB are rejected. Skills are never automatically installed.
- Focus-friendly mode is opt-in and is an accessibility/productivity presentation tool, **not** a diagnostic or treatment instrument.

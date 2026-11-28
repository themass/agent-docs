# GitHub Analyst Profile

Canonical Hermes profile for the GitHub Analyst role. Skills follow the AgentSkills layout: each capability has `SKILL.md` plus colocated `scripts/`, `assets/`, and `references/`.

## Install

```bash
cd hermes-dev/profiles/github
chmod +x install.sh
./install.sh
```

This copies into `~/.hermes/profiles/github` without overwriting an existing `config/tts-providers.yaml` or `SOUL.md`.

## Structure

See [skills/github-analyst/README.md](skills/github-analyst/README.md) for the full skill tree.

| Layer | Location | Role |
|-------|----------|------|
| Skills | `skills/github-analyst/*/` | SOP + scripts per capability |
| Orchestrator | `scripts/github-analyst.sh` | Cron/manual pipeline entry |
| Runtime config | `config/tts-providers.yaml` | TTS secrets (not in git) |
| Artifacts | `reports/YYYY/MM/` | Generated markdown & video |

## Commands

```bash
export HERMES_HOME=~/.hermes/profiles/github

"$HERMES_HOME/scripts/github-analyst.sh" daily
"$HERMES_HOME/scripts/github-analyst.sh" sop
"$HERMES_HOME/scripts/setup-cron.sh"
```

## Development

Edit skills under `skills/github-analyst/`, then re-run `./install.sh` or rsync to your live profile.

Legacy one-liner wrappers at `scripts/*.py` delegate to skill scripts for backward compatibility.

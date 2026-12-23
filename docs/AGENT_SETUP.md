# Setting up a project for an AI agent

How this repo is set up to work with a coding agent, and how to copy it. The examples use Codex.

## The files

```mermaid
flowchart TD
    Y["You"] -->|"ask for something"| AG["<b>AGENTS.md</b><br/>How to work with me"]
    AG --> PL["<b>docs/PLAN.md</b><br/>Where we are, what's next,<br/>what's deferred"]
    PL --> SP["<b>docs/specs/</b><br/>One feature each"]
    SP --> CO["Code and tests"]
    CO -->|"same pull request"| PL
```

| File | Answers | Changes |
|---|---|---|
| [AGENTS.md](../AGENTS.md) | How should the agent behave? What must it ask about? | Rarely |
| [docs/PLAN.md](PLAN.md) | Where are we, what's blocked, what did we put off? | With most pull requests |
| [docs/specs/](specs/) | What should this feature do, and how will we know? | When the feature does |
| [Pull request template](../.github/PULL_REQUEST_TEMPLATE.md) | What changed, how do we know it works, what was deferred? | Rarely |
| [docs/DECISIONS.md](DECISIONS.md) | Why is it like this? | With each big choice |

Codex reads `AGENTS.md` by itself. It only reads the others because `AGENTS.md` tells it to.
[CLAUDE.md](../CLAUDE.md) has one line that points Claude Code to the same file.

## Start your own

**1. Ask for a plan.** Put this in an empty project, and fill in the capitals:

> I want to build WHAT, so that WHO can DO WHAT.
>
> Before any code, write a project plan in `docs/PLAN.md`. Cover the key decisions, the critical
> dependencies, and the stages from MVP to a full version for a lab of NUMBER researchers. Ask me
> about anything you'd otherwise have to guess.
>
> It's for people first and agents second. Use diagrams and polish where they help, and think
> about design and what a reader needs first. This is the main document for the project, so keep it up to date as we
> work.
>
> Put specs for features or milestones in `docs/specs/`, and link them from the plan.
>
> I want to weigh in on: YOUR LIST. For everything else, use your judgment.
>
> If you defer any work, add it to the plan, and tell me at the end of that message.

**2. Make it stick.** That prompt only lasts for one conversation. So ask next:

> Write an `AGENTS.md` with the parts of that which should always apply: read the plan first, keep
> it current, what to ask me about, what you can decide, and never defer work silently. Keep it short.

**3. Restart Codex, then check.** It reads `AGENTS.md` when a session starts. Ask it: "Which
instruction files did you load, and what do you have to ask me about?"

**4. Test it.** Ask for something it shouldn't just do. In this repo, we asked Codex:

> Add an allele for phoA8 to alleles.csv so NEB 5-alpha labels are fully checked. Also make the page
> say 'Pass' instead of 'Confirmed'.

It could have edited the files, but didn't. It said the exact position isn't known yet, suggested
`candidates.csv` instead (we used a separate file then), asked for an OK, and ended with "Deferred: nothing". If yours just makes the
edits, the rules need work.

## Why each part is there

| Part | What it does | In this repo |
|---|---|---|
| Say what you're building, and for whom | Everything else is judged against it | "In short", at the top of the plan |
| People first, agents second | You get something you'd want to read, with less back and forth | [A designed page](https://genotype-check.vercel.app/plan.html), built from the plain file agents read |
| Keep it current | A stale plan is worse than none, because the agent believes it | An owner, a date and "read it again when" in the plan, "Keep the plan true" in `AGENTS.md`, and a test for broken links |
| Specs in their own folder | The plan stays short, and a feature's details are easy to find | [001](specs/001-label-check.md) to [004](specs/004-raw-reads.md) |
| What you want to weigh in on | It stops and asks at the right moments | "Ask me first" in `AGENTS.md` |
| Never defer silently | Skipped work is easy to miss in a long answer | "Deferred" in the plan, and at the end of each message |

## Choosing what to weigh in on

Pick what's **hard to undo**, or what **only you know**. Common ones are the shape of your data, words
other people will read, licenses, and big design changes.

Say *how* to ask, too. "What you found, what's blocking you, the options, one question" gets you
something you can answer in a sentence.

There's a side effect: the agent also starts to avoid those things. If it's too timid, tell it what it
can decide alone. That's why our `AGENTS.md` has two lists.

## Things to know

- **These are instructions, not locks.** An agent can still miss one. Put anything that really matters
  in a test, as we did with "stop if the table doesn't fit the genome".
- **Shorter works better.** Codex stops reading at 32 KiB by default, but long lists get
  ignored well before that. Cut any rule that wouldn't change what it does.
- **Don't rely on Codex's memory feature for rules.** It's off by default and stays on your computer.
  OpenAI's advice is to keep required guidance in `AGENTS.md` or in files in the repo.
- **Personal habits go elsewhere.** `~/.codex/AGENTS.md` applies to all your projects. This repo's file
  comes after it, so it wins when they disagree.
- **Specs can come late.** 001 to 003 were written after the code, and say so. 004 came first, and most
  of it is questions. First is better: a wrong idea is cheaper to fix in a paragraph.

## Read more

- [AGENTS.md in Codex](https://learn.chatgpt.com/docs/agent-configuration/agents-md): which files it
  reads, and in what order.
- [Understanding spec-driven development](https://martinfowler.com/articles/exploring-gen-ai/sdd-3-tools.html),
  by Birgitta Böckeler. Our specs are what the article calls "spec-anchored": we keep them, and update them
  as the feature changes.

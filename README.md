# Pivotglass

![Pivotglass — digital looking glass portal and wordmark](docs/brand/pivotglass-looking-glass-v1.png)

**Follow one clue to the whole story, and show your work.**

<a id="why-it-exists"></a>A suspicious web address shows up in an alert. Is it a
one-time mistake, or part of something bigger? Pivotglass helps you find out.
Start with a single clue, see what it connects to, and test your ideas
against the facts. Then share what you found in a clear, finished report.

Pivotglass runs on your own computer. You don't need an account, and you
don't need AI. Every fact keeps a note of where it came from and when, so
anyone can check your work.

**Watch the 78-second [Overview](docs/media/series-v1.5.0/pivotglass-overview-v1.5.0.mp4)**,
or the full [v1.5 video series](docs/media/series-v1.5.0/README.md): five short
films, about ten minutes in all.

Current release: **v1.5.2** · [What's new](CHANGELOG.md)

## See what it does

### Read a report and catch every clue

Open a threat report, an email, or a PDF. Pivotglass shows it on one side and
lists every web address, domain, and file it mentions on the other. Values
you have seen before are marked, and safe example values are labeled. You
decide which ones to keep.

![A sample report on the right; on the left, every web address and domain it mentions, with labels for known and example values](docs/media/readme/read-a-report.png)

### Start with a question, and know when it's answered

Write down what you need to know before you start digging. Pivotglass keeps
a checklist and tells you, from the facts you have collected, whether your
question is answered. Here it isn't yet, and the screen says so.

![A question card with its four-item checklist and the verdict "Not answered by available collection"](docs/media/readme/requirement-verdict.png)

### See how things connect

Pivotglass can check 24 sources of threat information, and 13 of them need
no account. The map draws only links that a source actually reported. When one server
points to dozens of look-alike addresses, they fold into a single bubble
("28 IPv4") so the map stays readable. Click it to open it up.

![A map of web domains and addresses joined by lines, with 28 similar addresses folded into one bubble](docs/media/readme/bundled-graph.png)

### Turn your findings into a finished report

Pick one of 19 report types, from a one-page briefing for leaders to a
package of detection rules for a security team. Reports draw their own
diagrams, such as the paths an attacker could take, or how hard each clue
would be for them to change. Print one, or save it as a PDF.

![An attack-path diagram from a report: two ways in, a jump host, a domain controller, and the database at the end](docs/media/readme/report-attack-graph.png)

![A Pyramid of Pain: the clues an attacker can change easily sit at the bottom, the hard ones at the top](docs/media/readme/pyramid-of-pain.png)

### Make it yours

Choose a character to guide you, from a calm analyst to a Victorian
detective, each with its own theme music. The music changes as your
investigation moves along.

<img src="docs/media/readme/characters.png" alt="The character menu: Default (Analyst), Ironclad, Deep Orbit, Rascal, Sleuth, Nightgrid, and Code Rain" width="300">

## Who it's for

- **Threat analysts** who turn reports into tracked findings and polished write-ups.
- **Threat hunters** who follow one clue to related servers and domains.
- **Security responders** who need a quick, sourced answer and a clear handoff to the next shift.
- **Students and mentors** who want to practice on a safe, offline example case.

It is not a shared server, a log-search tool, or a machine that hands you a
verdict. You make the calls. Pivotglass keeps the evidence straight.

## Why you can trust what it shows

- **It stays on your computer.** It only listens on your own machine, and the practice case never touches the internet.
- **Every fact shows its source.** Where it came from, when, and exactly what was received.
- **Lookups stay within limits you set.** When Pivotglass follows a trail, you choose how far it goes and how many requests it can make. It records every lookup it skips, and why.
- **Guesses are labeled as guesses.** If you connect an AI model, its ideas are marked as ideas. They change your case only when you accept them, and the AI can never write evidence or issue a report.
- **Gaps stay visible.** An empty spot means "we don't know yet," never "it's safe."

## Install

You need Python 3.12 or newer, Git, and [uv](https://docs.astral.sh/uv/).

```bash
git clone --branch v1.5.2 --depth 1 https://github.com/jarocki/pivotglass.git
cd pivotglass
uv sync --extra agent --frozen
uv run pivotglass --version   # pivotglass 1.5.2
```

Your data lives in `~/.pivotglass/`. The [Quick Start](docs/QUICKSTART.md)
covers updates, removal, and fixes for common problems.

## Try it in 10 minutes

You don't need a key, a model, or an account. The practice case is made up
and works offline.

1. **Start it:** run `uv run pivotglass`. It opens in your browser at `http://127.0.0.1:8765`.
2. **Load the practice case:** type `workspace learn quickstart` in the command box and press Enter.
3. **Check a clue:** under **Investigate**, pick `beacon-check.example` in the **Indicators** table. You'll see where it came from and what it links to.
4. **See the map:** choose **Visualize → Graph**. Four clues, three links.
5. **Find the open question:** type `analysis contradictions`. Two explanations fit the same facts, and the case tells you what evidence would settle it.
6. **Preview a report:** choose **Menu → Printable report**, press `z` to make it full screen, then **Print / save PDF**.

The [Quick Start](docs/QUICKSTART.md) walks through each step and what you should see.

## Get the most out of it

- <a id="the-investigation-loop"></a>**Ask, test, then decide.** Write the question, list the possible explanations, collect only what can tell them apart, and then judge ([how it works](docs/USER_GUIDE.md#the-investigation-workflow)).
- **Add the free keys first.** One free abuse.ch key turns on three sources ([setup](docs/USER_GUIDE.md#configuration-and-models)).
- **Start small.** Follow a trail one step deep, look at what came back, then go further ([pivoting](docs/USER_GUIDE.md#multi-hop-pivoting)).
- **Issue the report, don't screenshot it.** An issued report gets an ID, a version, and a fingerprint you can point to later ([reports](docs/USER_GUIDE.md#reports-and-exports)).
- **Fit the screen to you.** Change the width and text size, make any panel full screen with `z`, or press `⌘K` to find any command ([view controls](docs/USER_GUIDE.md#view-reading-and-attention)).

## Learn more

- [Quick Start](docs/QUICKSTART.md): install, first case, setup, and troubleshooting.
- [User Guide](docs/USER_GUIDE.md): every screen, command, and workflow.
- [Video series](docs/media/series-v1.5.0/README.md): five short narrated films.
- [Report types](docs/reports/README.md): what each of the 19 reports is for.
- [All documentation](docs/README.md): operations, design, integrations, and release records.
- [Support](SUPPORT.md) · [Philosophy](PHILOSOPHY.md) · [How we work](AGENTS.md)

## For developers

```bash
uv sync --extra agent --frozen
uv run pytest -q
uv run ruff check src tests
npm --prefix web ci && npm --prefix web test && npm --prefix web run lint && npm --prefix web run build
```

See the [repository map](docs/development/REPOSITORY_MAP.md) and the
[release process](docs/RELEASING.md).

## License

[MIT](LICENSE).

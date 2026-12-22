# Uneasy Alliances — playable web version

A browser version of **Uneasy Alliances**, the fan-made cooperative expansion for *Star Wars: Outer Rim*
by Mike Schoenfeld, so you can play it with your physical copy of the game without printing
and cutting hundreds of cards.

**▶ Play: https://gustavomicha.github.io/outer-rim-uneasy-alliances/**

The start page asks which version to play:

| | Version 2 (v2.2.01) | Version 3 (v3.1.01) |
|---|---|---|
| Players | 2 | 2 to 4 |
| Scenarios | 8 | 16, with rewards to earn |
| Event cards | 78 | 152 |
| Co-op jobs | 8 | 32 |
| Numbered cards | #101–148 | #101–420 |

Each version is a single self-contained HTML file: no server, no install, no internet needed once loaded.
Your game is saved in the browser, so closing the tab doesn't lose it, and each version keeps its own save.

## What it does

- **Setup** — pick the number of players (V3), a scenario and a difficulty (Easy / Medium / Hard), name the
  players and choose their player board colors. The co-op event deck is built for you: the right number of generic
  cards are removed at random, and the cards for 3 and 4 players and the scenario's themed cards are shuffled in.
- **Scenario sheet** — both sides are drawn in the style of the *Unfinished Business* ambition sheets.
  Click a slot to place or remove a goal token, flip between sides A and B, and track each player's fame.
  On side B the Cooperative Objective Marker location matching your goal tokens is highlighted, and every
  "Resolve card #…" reference opens that card.
- **Co-op event deck** — draw at the end of a turn, pass the turn automatically, discard the top card when
  defeated, and browse the discard pile. Cards can be rotated 180°, sent to a player's hand or discarded.
  On themed cards, the half that does not belong to your scenario is dimmed.
- **Numbered deck** — search a number or click it in the grid; V3 shows only the ones your game can use, unless you
  ask for all of them. Numbers with two versions pick
  one at random, and your scenario's job and crew cards are highlighted.
- **Co-op job market** — top card always face up, with shuffle, top-to-bottom and gain actions.
- Undo (Ctrl/Cmd+Z), a game log, and a loss screen when the event deck runs out.

## Installing it

The site is a progressive web app, so you can install it and play with no connection at all. The
**Click here to play locally** button on the start screen collects both options: it offers the browser's own
install dialog where that is supported, and a direct download of that version as a single HTML file everywhere else.

- **Desktop (Chrome / Edge):** open the link and click the install icon in the address bar, or use the
  browser menu → *Install Uneasy Alliances*. It then opens in its own window, without browser tabs.
- **Android (Chrome):** menu → *Add to Home screen* / *Install app*.
- **iPhone / iPad (Safari):** Share → *Add to Home Screen*.
- **No install at all:** download `v2.html` or `v3.html` (from that button, or from the repo) and open it by
  double-clicking. The whole app — cards, fonts and icons — lives inside that one file, so it needs nothing else.

Once installed, a service worker keeps the app on the device and it starts offline. When a new version is
published, it downloads in the background and a message invites you to reload.

Your game is stored by the browser (localStorage), on that device and browser only. Installed and
in-browser copies of the same URL share it; a downloaded local file keeps its own separate save.

## Credits

- **Expansion design:** Mike Schoenfeld — *Uneasy Alliances*, shared on BoardGameGeek:
  [version 2](https://boardgamegeek.com/thread/3058093/star-wars-outer-rim-uneasy-alliances-a-fan-made-co) and
  [version 3](https://boardgamegeek.com/thread/3805131/cooperative-expansion-uneasy-alliances-version-3), where he is
  asking for playtest feedback.
  Playtesting by Michelle Schoenfeld, Kevin Schoenfeld, Randy Comstock, Tony Teshera, Eric Lilja, Chris Steckly and
  Andrew Binns. German translation by Ingo Griebsch.
- **This web version:** built with [Claude Code](https://claude.com/claude-code).
- You need the base game *Star Wars: Outer Rim* and the *Unfinished Business* expansion to play.

### Fixes applied

**V2** — The event card that introduces Jabba's Gammorean says "Resolve card #148", but #148 is Erskin Semaj
(Mon Mothma's aide); the card described is Jubnuck, **#143**. The app shows #143 on that card.

**V3** — On the scenario sheets:

- *Stamping Out a Rebel Cell on Lothal*, 3 players: "Resolve Card #2026" is **#206**.
- *Fulcrum and Lever*, 4 players: the gear goal is for each player but has two circles; the app has four. Its last two
  jobs say "Both Players"; the app says three and all players, like the other 4-player sheets.
- *A Consuming Light on Naboo*, 4 players: the text asks for 6 combats but there are 8 circles, and for 60,000 credits when
  the 3-player sheet asks for 90,000. Left as printed, with a note on the sheet.

## Rebuilding it

The pages are generated from the expansion PDFs, which are not included in this repo.

1. Download the PDFs from the BGG threads above, keeping their names:
   - V2, in the repo root: `Uneasy Alliances - Outer Rim Cooperative (V2.2.01).pdf`.
   - V3, in a `v3/` folder: `Scenarios`, `Data Bank`, `Cooperative Event Deck` and `Cooperative Jobs`, each followed by
     ` - Uneasy Alliances (3.1.01).pdf`.
2. Put the *Unfinished Business* rulebook PDF (`sw07_outerrim_rulebook_v2-compressed.pdf`, from the
   [Fantasy Flight Games support page](https://www.fantasyflightgames.com/en/products/star-wars-outer-rim/))
   in the root too — the page frame is taken from it.
3. `pip install pymupdf pillow`
4. Run what you need, and always finish with `build_site.py`:

| Script | Output |
|---|---|
| `python build/build.py` | `v2.html` |
| `python build/extract_v3.py` | `build/scenarios_v3.json`, the text of the V3 sheets, read from the PDF |
| `python build/build_v3.py` | `v3.html` |
| `python build/build_site.py` | `index.html` (the start page), the manifest, the icons and the service worker |

The scripts cut every card out of the PDFs, check the scenario sheets, card numbers and deck sizes, and inline
everything (cards, fonts, icons) into each page.

- `build/app.html`, `build/app_v3.html` — the two apps: one template each, with all the markup, styles and logic.
- `build/launcher.html` — the start page.
- `build/common.py` — what the builds share.
- `build/app_classic.html` — an earlier dark theme of V2; add it to `TARGETS` in `build/build.py` to build it.
- `build/scenarios.json` — the text of the V2 scenario sheets.
- `build/assets/fonts/` — Source Sans 3, Saira Condensed and Montserrat (SIL Open Font License).

## Disclaimer

Unofficial fan project, free and non-commercial. Not affiliated with, endorsed by or sponsored by
Fantasy Flight Games, Asmodee or Lucasfilm. *Star Wars* and *Outer Rim* are trademarks of their respective
owners, and all game content remains the property of its owners. If you hold rights to any material here
and want it taken down, open an issue and it will be removed.

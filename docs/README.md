# Dokumentace Clown CMS

Clown CMS je sada balíčků, ze kterých se skládají weby. Společné věci
(administrace, entity, build, Docker) jsou v balíčcích, web obsahuje jen svůj
název, nastavení a vzhled. Jedna změna v balíčku se příkazem `clown rollout`
dostane do všech webů.

Tenhle repozitář (`clown-web`) je referenční web postavený jen na jádru a
zároveň místo, kde žije dokumentace celého systému.

## Co číst

| Dokument | Kdy |
|---|---|
| [`POSTUPY.md`](POSTUPY.md) | Chci něco udělat: nainstalovat systém, založit web, přidat addon, vydat změnu a rozšířit ji do webů, vyvíjet balíček lokálně. |
| [`CMS_CORE_ARCHITECTURE.md`](CMS_CORE_ARCHITECTURE.md) | Chci pochopit, jak to funguje: hierarchie balíčků, co dělá core a platforma, katalog addonů, extension points, rozhodnutí a jejich důvody, provozní detaily. |
| [`../README.md`](../README.md) | Jak spustit a rozšířit konkrétně tenhle web. |

README jednotlivých repozitářů popisují jejich detaily:
`clown-platform` (discovery, konfigurace `platform:`), `clown-web-skeleton`
(nový web), `clown-dev` (Docker, příkazy `clown`). Preset `clown-core-assets`
README nemá, jeho použití je v `CMS_CORE_ARCHITECTURE.md` (Frontend) a v
`webpack.js` presetu.

## Repozitáře

Všechny jsou soukromé na `github.com/libormatejka/`, lokálně v `~/projects/`.

| Repozitář | Co je | Výchozí větev |
|---|---|---|
| `clown-core` | jádro (`clown/core`) | `main` |
| `clown-platform` | discovery addonů, výchozí konfigurace webu (`clown/platform`) | `main` |
| `clown-<addon>` | 18 addonů (`clown/<addon>`) | `master`: taxonomy, revisions, front-extras, api, webmcp, ai, google-auth, gallery, portfolio, articles, blog, podcast, post, reviews; jinak `main` |
| `clown-core-assets` | npm preset pro build administrace | `master` |
| `clown-reviews-assets` | npm, box hodnocení na frontu | `master` |
| `clown-web-skeleton` | kostra nového webu (`clown/web-skeleton`) | `main` |
| `clown-dev` | sdílený Docker a wrapper `clown` | `main` |
| `clown-web` | referenční web a dokumentace | `main` |

Archivované (nepoužívat): `clown-gallery-assets`, `clown-ai-assets` (admin
JS je v composer balíčcích), `clown-log` (log je v core), `url-shortener`.

## Pravidla práce

Platí pro lidi i AI agenty:

- **Administraci nelze přebít z webu.** Změna administrace patří do
  `clown/core` nebo do addonu, nikdy do webu (šablony pod `override/Admin/`
  core odmítne).
- **Změna balíčku jde přes PR a zelené CI**, teprve potom merge a tag
  (`X.Y.Z`). Kompatibilní změna zvedá patch, nekompatibilní minor
  (viz [`CMS_CORE_ARCHITECTURE.md`](CMS_CORE_ARCHITECTURE.md#verze-a-distribuce)).
- **Do webů se změna dostane jen vydáním a `clown rollout`**, ne úpravou
  `vendor/` ani `dev-main` závislostí.
- **Tajné údaje** (GitHub token, hesla, API klíče) nepatří do gitu ani do
  chatu: token v proměnné `COMPOSER_AUTH` nebo z přihlášeného `gh`, secrets v
  GitHubu nastavuje vlastník (`gh secret set`), přístup k databázi a klíče
  webu v `config/local.neon`.
- **Akce, které jdou ven** (push, tag, nový repozitář, archivace, mazání
  větví na GitHubu), dělá AI agent až po výslovném souhlasu vlastníka.

## Historie

Návrh platformy (analýza variant, rizik a rozhodnutí) a plán jejího
zavádění po fázích byly v `PLATFORM_ANALYSIS.md` a `PLATFORM_PLAN.md`.
Platforma je od 2026-12-15 hotová, oba dokumenty jsou odstraněné a zůstávají
v historii gitu (`git log -- docs/PLATFORM_PLAN.md`). Co z nich platí dál
(rozhodnutí, rizika, nálezy), je v [`CMS_CORE_ARCHITECTURE.md`](CMS_CORE_ARCHITECTURE.md).
Historie extrakce Clown CMS z `collectorboy.cz` je v
`collectorboy/docs/archive/CMS_CORE_MIGRATION_PLAN.md`.

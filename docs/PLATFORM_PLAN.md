# Plán implementace: clown/platform

Plán navazuje na [`PLATFORM_ANALYSIS.md`](PLATFORM_ANALYSIS.md) (odkazy ve
tvaru „3.5“ znamenají kapitolu analýzy). Zaškrtáváme ho průběžně: úkol se
odškrtne, až je hotový a ověřený.

## Hlavní cíl

Systém, který staví weby z balíčků: **změna se udělá jednou v balíčku a
rozšíří se do všech webů** vydáním verze a příkazem pro aktualizaci webů
(rollout, 3.11). Všechny fáze slouží tomuto cíli; měřítkem je kontrola
„změna v `clown-core` → tag → rollout → změna je v obou webech“ ve fázi 8.

## Stav k 2026-12-14

Skutečný stav repozitářů, ověřený na disku. Rozpracovaná práce je zatím jen
lokálně (necommitnutá), proto u ní checkbox zůstává prázdný. Fáze 1
aktualizovaná po dokončení téhož dne.

| Fáze | Stav | Kde |
|---|---|---|
| 0 Rozhodnutí | hotovo | |
| 1 `clown-dev` | hotovo a ověřené (smoke test, oba weby běží současně, `*.localhost` v prohlížeči) | `libormatejka/clown-dev` |
| 2 Verze a CI | CI a `vcs` zdroje ve všech 19 PHP balíčcích na lokálních větvích `chore/ci`, lokálně prochází; CI zelené na GitHubu ve všech 19 PR, schéma `0.x` rozhodnuto; čeká merge PR a tagy | větve `chore/ci` |
| 3 Core | zamčení adminu, presentery addonů, dashboard a Log hotové lokálně (phpunit 168 OK, phpstan a phpcs hlásí chyby); autorizace nezačatá | `clown-core`, větev `feature/platform-core-hooks` |
| 4–9 | nezačato | |

## Pravidla

- Každá fáze (nebo její ucelená část) je samostatný PR v příslušném
  repozitáři. Odškrtnutí úkolu je součástí PR, který ho dokončí.
- **Před akcí, která jde ven (push tagů, vytvoření repozitáře, archivace nebo
  smazání starého repozitáře), se čeká na výslovné potvrzení.**
- Každý úkol má „hotovo, když“ (u fáze). Odškrtává se až po ověření, ne po
  napsání kódu.
- U změn v balíčcích jsou součástí úkolu testy (`phpunit`, `phpstan`, `phpcs`
  podle toho, co repozitář má).
- Plán je živý: změní-li se rozhodnutí, upraví se tady i v analýze.

Legenda: `(repozitář)` říká, kde se úkol dělá. *Rozpracováno:* kód
existuje, ale není commitnutý, zmergovaný nebo ověřený, takže úkol zůstává
nezaškrtnutý.

## Fáze 0: Rozhodnutí a příprava

- [x] Autorizace: dvě role (`admin`, `editor`), 3.5
- [x] Základní web: samostatný `clown/web-skeleton`, 3.10
- [x] Zmergovat PR #2 s analýzou (`clown-web`)
- [x] Potvrdit doporučení z kapitoly 8:
  - [x] Doručení Dockeru: checkout `clown-dev`
  - [x] Platforma: core plus infrastrukturní addony (cache, revisions, front-extras)
  - [x] Admin JS addonů: v composer balíčku addonu
  - [x] Admin bundle: začít variantou A, o B/C rozhodnout po spiku
  - [x] Privátní composer zdroj: odložit
- [x] Potvrdit rollout: `clown update` a `clown rollout` v `clown-dev`
  (3.11, kapitola 8)

## Fáze 1: `clown-dev` (sdílený Docker, 3.8)

Nezávislé na ostatních fázích, hned řeší kolizi portů a phpMyAdmin.

- [x] Vytvořit repozitář `clown-dev` (privátní, `libormatejka/clown-dev`)
- [x] Sdílený stack: reverzní proxy (Traefik), MariaDB, phpMyAdmin
  (`compose/stack.yml`, port 3306 se nepublikuje)
- [x] Php image a nginx šablona (převzít z `clown-web/.docker`): `docker/php`,
  nginx a php-fpm v jednom kontejneru (3.8), a `docker/node`
- [x] Compose fragment pro web: `php` kontejner v sdílené síti, adresa
  `<web>.localhost` (`compose/web.yml`)
- [x] Wrapper `clown`: `up`, `down`, `exec`, `build` (navíc `stack` a `compose`)
- [x] `clown init`: vytvoří databázi a uživatele pro web a zapíše údaje do
  jeho lokální konfigurace (`config/local.neon`, `parameters.doctrine.*`)
- [x] Smoke test `clown-dev` (`tests/smoke.sh`) projde: 46 kontrol OK
  (2026-12-14)
- [x] Ověřit adresy `*.localhost` v prostředí WSL2 (prohlížeč ve Windows i curl)
- [x] Napojit `clown-web` na `clown-dev` (Makefile volá wrapper `clown`,
  smoke test webu projde)
- [x] Napojit `url-shortener` na `clown-dev` (stejně; větev
  `feature/clown-dev` v `url-shortener`)
- [x] Odebrat vlastní Docker z obou webů (`.docker/`, `local.neon.dist`);
  weby nemají žádný `docker-compose.yml`
- [x] README `clown-dev`: instalace, přidání nového nástroje, přidání webu

Poznámka: port 80 dnes na stroji drží kontejner `Nginx` z `collectorboy`.
Do jeho přesunu pod `clown-dev` je potřeba `CLOWN_HTTP_PORT` jiný než 80
(viz `.env.example`).

**Hotovo, když:** `clown-web` i `url-shortener` běží současně, jeden
phpMyAdmin vidí obě databáze a nový nástroj lze přidat jen v `clown-dev`.

## Fáze 2: Verze a distribuce (3.9)

Tagy jsou základ rolloutu (3.11): web drží verze balíčků a změna se do něj
dostane až vydáním nové verze. Žádný balíček dnes nemá tag.

Stav 2026-12-14: všechny PHP balíčky mají lokální větev `chore/ci`
(v `clown-core` ve worktree `~/projects/clown-core-ci`) s CI a `vcs` zdroji.
Kroky z `ci.yml` (composer update proti `main` z GitHubu, PHPUnit, PHPStan,
PHPCS) prošly lokálně ve všech 19 balíčcích. Na GitHub zatím nic nešlo.

**Pořadí vůči fázi 3:** změny v core z fáze 3 zamykají admin (override šablon
pod `Admin/` v debug režimu spadne). Weby dnes táhnou `dev-main` a
`clown-web` přebíjí `Admin/@layout.latte`, takže merge fáze 3 do `main`
před zavedením verzí by `clown-web` po `composer update` rozbil. Buď nejdřív
tagy a verze ve webech, nebo do té doby weby přišpendlit na commit core.

- [x] Rozhodnout schéma verzí: `0.x` od `0.1.0` do dokončení platformy, potom `1.0.0` (3.9)
- [ ] Odstranit pevné `path` repozitáře `/clown-*` z `composer.json` všech
  addonů a nahradit je `vcs` zdroji; lokální vývoj přes `composer.dev.json`
  (3.9) (*rozpracováno:* commitnuto na `chore/ci` ve všech addonech, čeká
  na push a merge)
- [ ] CI pro `clown-core` (phpunit, phpstan, phpcs) (*rozpracováno:*
  `chore/ci` opravuje 18 nálezů PHPStan a 21 PHPCS z `main`, lokálně vše
  prochází; čeká na push a merge)
- [ ] CI pro addony: testy proti aktuálnímu core (*rozpracováno:* `ci.yml`
  ve všech 18 addonech včetně `clown-google-auth`, lokálně prochází;
  `clown-affiliate-shorturl` měl ruleset PHPCS s namespace z `clown-redirect`,
  `clown-revisions` jeden nález PHPStan; opraveno)
- [x] Push větví `chore/ci` a PR v 19 repozitářích
- [x] Secret `COMPOSER_AUTH` v 17 repozitářích s `clown/*` závislostmi
  (fine-grained token, Contents: Read-only; platnost hlídat, po vypršení
  CI padá na 403)
- [x] CI na GitHubu je zelené ve všech 19 repozitářích (2026-12-14)
- [ ] Po zavedení tagů přepnout `require` addonů z `*@dev` na verze
  (`clown/core: ^0.1` apod.) a CI tím pádem z `main` na vydané verze
- [ ] Otagovat PHP balíčky (**po potvrzení před pushem tagů**):
  `clown-core`, `clown-taxonomy`, `clown-gallery`, `clown-revisions`,
  `clown-cache`, `clown-front-extras`, `clown-redirect`, `clown-blocks`,
  `clown-articles`, `clown-portfolio`, `clown-podcast`, `clown-blog`,
  `clown-post`, `clown-reviews`, `clown-api`, `clown-webmcp`, `clown-ai`,
  `clown-google-auth`, `clown-affiliate-shorturl`
- [ ] Otagovat npm balíčky (`clown-core-assets`, `clown-gallery-assets`,
  `clown-ai-assets`, `clown-reviews-assets`), nebo je sloučit do addonů (fáze 6)
- [ ] V `clown-web` a `url-shortener` nahradit `dev-main` a `#master` verzemi

**Hotovo, když:** žádný web neodkazuje na `dev-main` ani `#master` a změna v
`main` balíčku se projeví až po vydání tagu.

## Fáze 3: Core (3.4, 3.5)

Stav: prvních pět úkolů je napsaných na větvi `feature/platform-core-hooks`
v `clown-core` (necommitnuto, 38 souborů). `phpunit` projde (168 testů), ale
`phpstan --level 7` a `phpcs` hlásí chyby, část už v `main`. Pořadí vůči
fázi 2 viz poznámka tam.

- [ ] Dashboard přesunout z `clown-web` do core, tag `clown.dashboardWidget`
  pro karty addonů (`clown-core`) (*rozpracováno:* `DashboardWidgetRegistry`,
  `CoreDashboardWidgetProvider`, nová šablona dashboardu)
- [ ] Stránka Log aktivit a její menu provider do core (`clown-core`)
  (*rozpracováno:* `Admin/Log/LogPresenter`, `LogAdminMenuProvider`)
- [ ] Tag `clown.presenterFallback` pro presentery addonů, platí pro libovolný
  modul (`clown-core`, 3.3) (*rozpracováno*)
- [ ] `PresenterFactory`: pro modul `Admin` fallbacky před mapováním webu,
  mimo `Admin` zůstává přednost webu (`clown-core`, 3.4) (*rozpracováno:*
  včetně testu odkazů `PresenterFallbackLinksTest`)
- [ ] Allowlist `clownCore.overridable: [Front/*]`, pokus o override pod
  `Admin/` v debug režimu spadne (`clown-core`, 3.4) (*rozpracováno:*
  `ForbiddenTemplateOverrideException`, allowlist s `Admin` odmítne už při
  kompilaci)
- [ ] Commitnout a zmergovat větev `feature/platform-core-hooks` (**po
  vyřešení pořadí vůči fázi 2**)
- [ ] Autorizace (`clown-core`, 3.5), nezačato:
  - [ ] Role na entitě `User`
  - [ ] Jedna společná továrna na identitu; použít ve všech čtyřech místech
    (`PasswordAuthenticator`, `TwoFactorPresenter`, `UserPresenter`,
    `GoogleOAuthLoginProvider` v `clown-google-auth`)
  - [ ] Autorizátor nad `Nette\Security\Permission`
  - [ ] `AdminMenuItem` s povinnou rolí; menu se filtruje podle role
  - [ ] Kontrola role v `AdminPresenter` při každém požadavku (ne jen v menu)
  - [ ] Správu uživatelů smí jen `admin`
  - [ ] Poslední `admin` si nesmí odebrat roli ani se smazat
  - [ ] Změny rolí do Logu aktivit
  - [ ] Role pro stávající admin sekce addonů (`editor` vs. `admin`)
- [ ] Testy pro vše výše

**Hotovo, když:** web nemůže přebít admin presenter ani šablonu, `editor`
nevidí a nedostane se na sekce `admin` ani přímou adresou, a dashboard a Log
jsou v core.

## Fáze 4: Migrace (3.7)

Poznámka k pořadí: migrace jádra se generují až po přidání role na `User`
(fáze 3), aby počáteční migrace obsahovala sloupec. Do vzniku prvního
produkčního webu lze počáteční migrace přegenerovat.

- [ ] Počáteční migrace `clown-core` ze stávajících osmi tabulek
  (`media_library`, `menu`, `menu_item`, `page`, `user`, `login_attempt`,
  `log_type`, `log`), složka `migrations/` v balíčku
- [ ] Počáteční migrace ve všech balíčcích s entitou, **v pořadí grafu
  závislostí** (časové značky): `taxonomy`, `gallery`, `revisions`,
  `redirect`, `blocks`, `articles`, `portfolio`, `podcast`, `blog`, `post`,
  `reviews`, `api`, `webmcp`, `affiliate-shorturl`
- [ ] Vlastní `Comparator` (řazení podle časové značky bez namespace),
  vyzkoušet nejdřív v `clown-web`
- [ ] Ověřit na čisté databázi: `migrate` vytvoří celé schéma a
  `orm:validate-schema` nehlásí rozdíl
- [ ] Odstranit `schema-tool:create/drop` z Makefile, nahradit `migrate`

**Hotovo, když:** čistá databáze + `migrate` = kompletní schéma bez zásahu
webu, v libovolné kombinaci addonů.

## Fáze 5: `clown/platform` (3.1, 3.3)

- [ ] Vytvořit repozitář `clown/platform` (`type: library`)
- [ ] **Prototyp na `clown-affiliate-shorturl`** (ověří body z kapitoly 9):
  - [ ] `extra.clown` s `name`, `extension`, `migrations`
  - [ ] Doctrine mapping přes `MappingHelper` v `beforeCompile()`
  - [ ] Runtime hook (`AffiliateUrlStartup::register()`) přes `addSetup`
  - [ ] Presenter přes tag `clown.presenterFallback`
  - [ ] Odstranit ruční kroky z webu (`doctrine.neon`, `index.php`, stuby)
- [ ] Třída pro určení zapnutých addonů (`installed.json`, graf z `require`,
  opt-out ze `site.neon`), sdílená discovery a příkazem pro asset entry
- [ ] Discovery v `Bootstrap` přes `Configurator::onCompile`
- [ ] Extension `platform` zaregistrovaná jako první
- [ ] Opt-out addonů a „výchozí vypnuto“ pro `api`, `webmcp`, `ai`
- [ ] Přepis pozic menu v konfiguraci
- [ ] Invalidace cache kontejneru: hash `installed.json` jako statický parametr
- [ ] Přesun z webu do platformy: `PackageCatalogService` a stránka Balíčky,
  `RouterFactory`, obecný `SeedCommand`, `AssetManifestResolver`
- [ ] `SeedCommand`: první uživatel je `admin`
- [ ] Konzolové příkazy `addons:list` a `clown:assets:entry`
- [ ] `extra.clown` doplnit do všech addonů a smazat zastaralé komentáře o
  ručním mappingu
- [ ] Testy platformy

**Hotovo, když:** po `composer require` addonu a `migrate` se objeví jeho
admin sekce, entita i runtime hook bez zásahu do kódu webu, a vypnutý addon
se nezaregistruje.

## Fáze 6: Admin frontend (3.6)

- [ ] Preset v `clown-core-assets`: admin entry, webpack konfigurace včetně
  TinyMCE pravidla, jedna obecná `@source` cesta `vendor/clown/**`
- [ ] Admin JS addonů přesunout do jejich composer balíčků (`assets/admin/`),
  `extra.clown.adminEntry` (`clown-gallery`, `clown-ai`)
- [ ] `clown:assets:entry` generuje entry bez vypnutých addonů
- [ ] `clown build` v `clown-dev`: `composer install`, `clown:assets:entry`,
  `npm run build`
- [ ] Ověřit relativní cestu `@source` při symlinkované instalaci balíčku
- [ ] Ověřit, že se sdílené závislosti (jQuery, TinyMCE) nezdvojí
- [ ] Odstranit `assets/admin.js` a admin část `webpack.config.js` z webů
- [ ] Spike varianty B/C (velikost CSS, doručení do `www/`) a rozhodnutí

**Hotovo, když:** web nemá žádný vlastní admin JS ani webpack konfiguraci
pro admin a admin addonů funguje jen z jejich balíčků.

## Fáze 7: `clown/web-skeleton` (3.10)

- [ ] Vytvořit repozitář `clown/web-skeleton` (`type: project`)
- [ ] `composer.json` (výběr addonů, `repositories`), `config/site.neon`,
  `app/Bootstrap.php`
- [ ] Front šablony a front assety (`app/templates/override/Front`, `assets/front`)
- [ ] Žádný admin kód ani override pod `Admin/`
- [ ] Spuštění přes `clown-dev`
- [ ] CI: build skeletonu proti aktuálním verzím všech balíčků
- [ ] Ověřit `composer create-project` na čistém adresáři

**Hotovo, když:** nový web vznikne příkazem `composer create-project`,
spustí se přes `clown-dev` a po přihlášení funguje celá administrace.

## Fáze 8: Znovu postavit weby a rollout (3.11)

- [ ] Z `clown-web` a `url-shortener` vytáhnout unikátní věci: front šablony
  a styly, branding z `common.neon`
- [ ] Postavit `clown-web` ze skeletonu
- [ ] Postavit `url-shortener` ze skeletonu s addonem `clown/affiliate-shorturl`
- [ ] Smoke test (`tools/smoke-test.py`) pro oba weby
- [ ] Ověřit, že oba weby běží současně a admin je v obou stejný
- [ ] Ověřit roli `editor` na obou webech
- [ ] `clown update` v `clown-dev` pro jeden web: `composer update 'clown/*'`,
  smazání `temp/cache`, `migrate`, build assetů, smoke test; při chybě skončí
  a vypíše, co selhalo
- [ ] Seznam webů v `clown-dev` (lokální, mimo git) a `clown rollout`:
  `clown update` postupně pro všechny weby ze seznamu, souhrn na konci
- [ ] **Ověřit celý cyklus:** změna v `clown-core` → tag → `clown rollout` →
  změna je v obou webech a smoke testy projdou
- [ ] Archivovat staré repozitáře (**po výslovném potvrzení**)

**Hotovo, když:** oba weby běží ze skeletonu, jedna změna v balíčku se do obou
dostane jedním `clown rollout` a platí kritéria úspěchu z kapitoly 0 analýzy.

## Fáze 9: Dokumentace a úklid

- [ ] Aktualizovat `CMS_CORE_ARCHITECTURE.md` (stuby, discovery, migrace,
  `extra.clown`, autorizace)
- [ ] README `clown/platform` a `clown/web-skeleton`
- [ ] Postup „přidat nový addon“, „přidat nový web“ a „vydat změnu balíčku
  a rozšířit ji do webů“
- [ ] `PLATFORM_ANALYSIS.md` označit jako implementováno

## Kritéria úspěchu (z kapitoly 0 analýzy)

- [ ] Změna administrace se dělá na jednom místě a do webů se dostane
  aktualizací balíčku
- [ ] Vydaná změna balíčku se do všech webů dostane jedním příkazem
  (`clown rollout`)
- [ ] Změna Dockeru se dělá na jednom místě (`clown-dev`)
- [ ] Nový web vznikne z tenkého základu a nekopíruje administraci, Docker ani build
- [ ] Web nemůže administraci přebít, jen ji nastavit
- [ ] Weby běží vedle sebe na jednom vývojovém stroji
- [ ] Do administrace lze pustit další uživatele díky rolím

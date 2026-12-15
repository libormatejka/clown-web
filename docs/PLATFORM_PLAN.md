# Plán implementace: clown/platform

Plán navazuje na [`PLATFORM_ANALYSIS.md`](PLATFORM_ANALYSIS.md) (odkazy ve
tvaru „3.5“ znamenají kapitolu analýzy). Zaškrtáváme ho průběžně: úkol se
odškrtne, až je hotový a ověřený.

## Hlavní cíl

Systém, který staví weby z balíčků: **změna se udělá jednou v balíčku a
rozšíří se do všech webů** vydáním verze a příkazem pro aktualizaci webů
(rollout, 3.11). Všechny fáze slouží tomuto cíli; měřítkem je kontrola
„změna v `clown-core` → tag → rollout → změna je v obou webech“ ve fázi 8.

## Stav k 2026-12-15

**Všechny fáze 0–9 jsou hotové a kritéria úspěchu splněná (2026-12-15).**

Skutečný stav repozitářů, ověřený na disku. Rozpracovaná práce je zatím jen
lokálně (necommitnutá), proto u ní checkbox zůstává prázdný. Fáze 1
aktualizovaná po dokončení téhož dne.

| Fáze | Stav | Kde |
|---|---|---|
| 0 Rozhodnutí | hotovo | |
| 1 `clown-dev` | hotovo a ověřené (smoke test, oba weby běží současně, `*.localhost` v prohlížeči) | `libormatejka/clown-dev` |
| 2 Verze a CI | hotovo: 19 PHP a 4 npm balíčky ve verzi `0.1.0`, CI zelené, weby na verzích | |
| 3 Core | core hotové: `clown/core 0.3.1` (zamčení adminu, dashboard, Log a Balíčky v core, autorizace admin/editor, úprava vlastního profilu), oba weby na `^0.3`; 17 addonů na `^0.3` vydaných jako `0.2.0`; fáze 3 hotová | `clown-core` |
| 4 Migrace | hotovo: `clown/core 0.3.2` a 13 addonů `0.2.1` s počátečními migracemi, `InitialMigration` převezme existující databázi, weby na migracích z core | |
| 5 Platforma | hotovo a vydáno: `clown/platform 0.1.0`, `clown/core 0.3.3`, nové patch verze všech 18 addonů, oba weby na platformě | `clown-platform` |
| 6 Admin frontend | hotovo a vydáno: preset v `clown-core-assets 0.1.1`, admin JS addonů v balíčcích, `clown build` s `clown:assets:entry`, oba weby bez vlastního admin JS | `clown-core-assets` |
| 7 Skeleton | hotovo a vydáno: `clown/web-skeleton 0.1.0`, `clown/platform 0.1.2` (`boot()`, `web.neon`), `clown/core 0.3.4` (`$webTitle` v hlavičce a patičce); CI kostry zelené v obou variantách | `clown-web-skeleton` |
| 8 Rollout | hotovo: `clown-web` ze skeletonu, `clown update`/`clown rollout` (`clown-dev` PR #2), cyklus ověřený vydáním `clown/core 0.3.5`; staré repozitáře archivované | `clown-dev` |
| 9 Dokumentace | hotovo: `CMS_CORE_ARCHITECTURE.md` přepsaný na stav s platformou, nový `POSTUPY.md`, analýza označená jako implementovaná | `clown-web/docs` |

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
dostane až vydáním nové verze.

Stav 2026-12-14: hotovo. Všech 19 PHP balíčků a 4 npm balíčky jsou vydané
jako `0.1.0`, CI je zelené a oba weby jsou na verzích.

**Pořadí vůči fázi 3:** weby jsou na `^0.1`, takže merge fáze 3 do `main`
je už nerozbije. Zamčení adminu je nekompatibilní změna, vydá se proto jako
`0.2.0`. Weby na ni přejdou hned (ne až ve fázi 8): stačilo z nich odstranit
přebité admin layouty a vlastní admin presentery (Dashboard, Log, Balíčky),
které teď dodává core. Je to zároveň první ostrý rollout nekompatibilní verze.

- [x] Rozhodnout schéma verzí: `0.x` od `0.1.0` do dokončení platformy, potom `1.0.0` (3.9)
- [x] Odstranit pevné `path` repozitáře `/clown-*` z `composer.json` všech
  addonů a nahradit je `vcs` zdroji; lokální vývoj přes `composer.dev.json` (3.9)
- [x] CI pro `clown-core` (phpunit, phpstan, phpcs); opraveno 18 nálezů
  PHPStan a 21 PHPCS z `main`
- [x] CI pro addony (`ci.yml` ve všech 18 addonech včetně `clown-google-auth`;
  `clown-affiliate-shorturl` měl ruleset PHPCS s namespace z `clown-redirect`,
  `clown-revisions` jeden nález PHPStan; opraveno)
- [x] Push větví `chore/ci` a PR v 19 repozitářích
- [x] Secret `COMPOSER_AUTH` v 17 repozitářích s `clown/*` závislostmi
  (fine-grained token, Contents: Read-only; platnost hlídat, po vypršení
  CI padá na 403)
- [x] CI na GitHubu je zelené ve všech 19 repozitářích (2026-12-14)
- [x] Přepnout `require` addonů z `*@dev` na `^0.1`; CI tím testuje proti
  vydaným verzím
- [x] Otagovat PHP balíčky `0.1.0` v pořadí grafu závislostí: `clown-core`;
  `taxonomy`, `revisions`, `cache`, `front-extras`, `redirect`, `blocks`,
  `api`, `webmcp`, `ai`, `google-auth`, `affiliate-shorturl`; `gallery`,
  `portfolio`; `articles`, `blog`, `podcast`, `post`, `reviews`
- [x] Otagovat npm balíčky `0.1.0` (`clown-core-assets`, `clown-gallery-assets`,
  `clown-ai-assets`, `clown-reviews-assets`); sloučení admin JS do addonů
  zůstává ve fázi 6
- [x] V `clown-web` a `url-shortener` nahradit `dev-main` a `#master` verzemi
  (`clown/core: ^0.1`, `clown-core-assets#semver:^0.1.0`), smoke testy prošly
- [x] Šablona `ci.yml` v `clown-core` je shodná s addony (ověřeno 2026-12-15)
- [x] `clown build` umí `npm install` soukromých `github:` závislostí (token
  přes `GIT_CONFIG_*`, `clown-dev` PR #1, fáze 6)

**Hotovo, když:** žádný web neodkazuje na `dev-main` ani `#master` a změna v
`main` balíčku se projeví až po vydání tagu.

## Fáze 3: Core (3.4, 3.5)

Stav: prvních pět úkolů je napsaných na větvi `feature/platform-core-hooks`
v `clown-core` (necommitnuto, 38 souborů). `phpunit` projde (168 testů), ale
`phpstan --level 7` a `phpcs` hlásí chyby, část už v `main`. Pořadí vůči
fázi 2 viz poznámka tam.

- [x] Dashboard přesunout z `clown-web` do core, tag `clown.dashboardWidget`
  pro karty addonů (`clown-core`)
- [x] Stránka Log aktivit a její menu provider do core (`clown-core`)
- [x] Tag `clown.presenterFallback` pro presentery addonů, platí pro libovolný
  modul (`clown-core`, 3.3)
- [x] `PresenterFactory`: pro modul `Admin` fallbacky před mapováním webu,
  mimo `Admin` zůstává přednost webu (`clown-core`, 3.4)
- [x] Allowlist `clownCore.overridable: [Front/*]`, pokus o override pod
  `Admin/` v debug režimu spadne (`clown-core`, 3.4)
- [x] Stránka Balíčky (`PackageCatalogService`, `Admin:Packages`) z webů do
  core, cesta `clownCore.composerLockPath` (`clown-core`); původně plánováno
  do platformy (fáze 5), ale web ji po zamčení adminu mít nemůže
- [x] Písma admin tématu (Inter, Ubuntu) do admin layoutů core; weby kvůli nim
  přebíjely `Admin/@layout.latte` (`clown-core`)
- [x] Weby: odstranit `override/Admin/`, `App\Module\Admin\*` a jejich služby
  (`clown-web`, `url-shortener`); ověřeno smoke testem s core z větve
- [x] Rebase na nový `main`, PR, zelené CI, merge, vydat `clown/core 0.2.0`
- [x] Weby na `clown/core: ^0.2`, smoke test, PR, merge
- [x] Addony na `clown/core ^0.3`, vydáno jako `0.2.0` v 17 addonech
  (2026-12-15):
  - [x] Admin presentery přes tag `clown.presenterFallback` v extension addonu
    (forwarding stuby webu v `App\Module\Admin` core od 0.2 nepoužije);
    `clown-ai` bere místo syrové cesty `MediaLibraryPath`, takže web už
    nemusí jeho presenter registrovat ručně
  - [x] Povinná role v `AdminMenuItem`: obsahové addony (`taxonomy`,
    `blocks`, `gallery`, `portfolio`, `articles`, `blog`, `podcast`, `post`,
    `reviews`) `Role::Editor`; `redirect`, `affiliate-shorturl` a `api`
    `Role::Admin`. `Admin:Ai` nemá položku menu, takže je podle 3.5 jen pro
    admina (citlivý addon); editor dostane na AI pomocníka 403
  - [x] `clown-google-auth` vyrábí identitu přes `IdentityFactory` (s rolí)
  - [x] `clown-taxonomy`: odkazy `tag:`/`category:` malými písmeny přepsány
    na `Tag:`/`Category:` (fallbacky core rozlišují velikost písmen, mapování
    webu dřív ne)
  - [x] Všechny addony vyžadují `clown/core: ^0.3`, závislé addony
    `clown/taxonomy`, `gallery`, `revisions` `^0.2`; vydání jako `0.2.0`
    (změna požadavku na core je nekompatibilní). `clown-cache` na core
    nezávisí a zůstává `0.1.0`
  - [x] Ověřeno na testovacím webu se 14 addony (kopie `clown-web`
    ve scratchpadu, core 0.3.1): menu, 403 pro editora u `redirect`,
    `affiliate-shorturl`, `api` a `ai`, výpisy a formuláře všech sekcí,
    uložení kategorie, štítku a bloku editorem (79 kontrol)
  - [x] PR, zelené CI, merge a tag `0.2.0` ve 3 vlnách podle závislostí:
    `taxonomy`, `revisions`, `front-extras`, `redirect`, `blocks`, `api`,
    `webmcp`, `ai`, `google-auth`, `affiliate-shorturl`; potom `gallery`,
    `portfolio`; nakonec `articles`, `blog`, `podcast`, `post`, `reviews`.
    Testovací web pak prošel stejnými kontrolami i s vydanými verzemi
    z GitHubu
  - Pozn.: CI na GitHubu se zastavilo na rozpočtu Actions $0 (vyčerpané
    zahrnuté minuty, většinu spotřebuje hodinový workflow v
    `agent-eshop-availability`); rozpočet je navýšený
- [x] Autorizace (`clown-core`, 3.5), vydáno jako `clown/core 0.3.0`:
  - [x] Role na entitě `User`; sloupec má v databázi výchozí `admin`, aby
    stávající uživatelé o práva nepřišli, nový uživatel z kódu je `editor`
  - [x] Jedna společná továrna na identitu (`IdentityFactory`) v core:
    `PasswordAuthenticator`, `TwoFactorPresenter`, `UserPresenter`.
    `GoogleOAuthLoginProvider` je v addonu, viz úkol pro addony výše
  - [x] Role a stav účtu se při každém admin požadavku srovnají s databází
    (`IdentityRefresher`): změna role platí hned, deaktivovaný se odhlásí
  - [x] Autorizátor nad `Nette\Security\Permission` (`AdminAuthorizator`);
    admin presenter bez deklarace smí jen `admin`
  - [x] `AdminMenuItem` s povinnou rolí; menu a karty dashboardu se filtrují
    podle role
  - [x] Kontrola role v `AdminPresenter` při každém požadavku (403)
  - [x] Správu uživatelů, Log a Balíčky smí jen `admin`
  - [x] Poslední aktivní `admin` si nesmí odebrat roli ani se deaktivovat
  - [x] Přidělení a změny rolí do Logu aktivit
  - [x] Weby: migrace sloupce `role`, uživatel ze seedu je `admin`
    (`clown-web`, `url-shortener`); ověřeno end-to-end (redaktor vytvořený
    přes formulář nevidí ani neotevře Uživatele, Log a Balíčky)
  - [x] Vydat `clown/core 0.3.0`, weby na `^0.3`
  - [x] Úprava vlastního účtu v `Admin:Profile:edit` (osobní údaje, změna
    hesla s ověřením současného), i pro editora; vydáno jako `clown/core
    0.3.1`, do webů se dostalo jen `composer update` bez změny `composer.json`
- [x] Testy pro vše výše (core: 247 testů)

**Hotovo, když:** web nemůže přebít admin presenter ani šablonu, `editor`
nevidí a nedostane se na sekce `admin` ani přímou adresou, a dashboard a Log
jsou v core.

## Fáze 4: Migrace (3.7)

Poznámka k pořadí: migrace jádra se generují až po přidání role na `User`
(fáze 3), aby počáteční migrace obsahovala sloupec. Do vzniku prvního
produkčního webu lze počáteční migrace přegenerovat.

Stav 2026-12-15: hotovo a vydáno: `clown/core 0.3.2`, 13 addonů `0.2.1`,
oba weby na `^0.3.2`. S vydanými verzemi z GitHubu znovu ověřeno: čistá
databáze + `migrate` pro všech 5 kombinací bez rozdílu ve schématu
a e2e administrace se všemi addony.

- [x] Počáteční migrace `clown-core` z osmi tabulek (`log`, `log_type`,
  `login_attempt`, `media_library`, `menu`, `menu_item`, `page`, `user`),
  složka `migrations/` v balíčku, `Version20261215000000`
- [x] Počáteční migrace ve 13 addonech s entitou, časové značky v pořadí
  grafu (`Version20261215000100` až `…001300`): `taxonomy`, `gallery`,
  `redirect`, `blocks`, `articles`, `portfolio`, `podcast`, `blog`, `post`,
  `reviews`, `api`, `webmcp`, `affiliate-shorturl`. `revisions` má jen
  rozhraní, tabulku nemá. Vygenerováno z entit (`migrations:diff` po
  jednom balíčku, MariaDB); každá migrace sahá jen na tabulky svého balíčku
- [x] Předek `InitialMigration` v core: na čisté databázi založí tabulky;
  databázi, kde už jsou **všechny** tabulky migrace (weby je mají ze svých
  migrací, collectorboy přes schema-tool), převezme bez SQL a zapíše se jako
  provedená; při části tabulek skončí chybou a nic nezmění. (Přeskočení přes
  `skipIf` nestačí, `doctrine/migrations` přeskočenou migraci nezapíše.)
- [x] `VersionComparator` v core (řazení podle časové značky bez namespace),
  web ho nastaví v `doctrine.migrations.comparator`. Bez něj migrace na čisté
  databázi spadnou na cizím klíči (`article` před `gallery`); platforma ho
  ve fázi 5 nastaví sama
- [x] Ověřeno na čisté databázi (testovací web): `migrate` vytvoří celé
  schéma a schema-tool nehlásí rozdíl kromě vlastní tabulky
  `doctrine_migrations`, pro kombinace jen core / blog / post+reviews+api /
  redirect+affiliate+webmcp+blocks / vše; `migrate first` vše odstraní.
  Filtr `schemaAssetsFilter` na `doctrine_migrations` nepoužívám: skryl by
  tabulku i samotnému `doctrine/migrations`
- [x] Weby: vlastní čtyři migrace (jen tabulky core) smazané, registrují
  migrace core a comparator, `clown/core: ^0.3.2`; lokální databáze obou webů
  převzaté (migrace core zapsaná bez SQL, staré záznamy smazané přes
  `migrations:version --delete`, postup v README), smoke test 20/20
- [x] `schema-tool:create` v Makefile nahrazený `migrate` (`make db`);
  `schema-tool:drop --full-database` zůstává jako reset vývojové databáze
- [x] CI balíčků kontroluje PHPStan a PHPCS i v `migrations/`; test v core
  hlídá, že počáteční migrace zakládá právě tabulky entit core

**Hotovo, když:** čistá databáze + `migrate` = kompletní schéma bez zásahu
webu, v libovolné kombinaci addonů.

## Fáze 5: `clown/platform` (3.1, 3.3)

Stav 2026-12-15: hotovo a vydáno: `clown/platform 0.1.0` (nový repozitář
`libormatejka/clown-platform`), `clown/core 0.3.3` a addony (13 s entitami
`0.2.2`; `ai`, `front-extras`, `google-auth`, `revisions` `0.2.1`; `cache`
`0.1.1`); oba weby na vydaných verzích, smoke test 20/20 na jejich
lokálních databázích (migrace beze změny). Ověřeno na
testovacím webu (kopie `clown-web` s path repozitáři): všech 18 addonů po
`composer require` a `migrate` bez zásahu do kódu webu, schema-tool bez
rozdílu, e2e administrace 79/79, runtime hooky `clown/redirect` a
`clown/affiliate-shorturl` na cestách mimo routy webu; převedený `clown-web`
na čisté databázi smoke test 20/20.

- [x] Repozitář `clown/platform` (`type: library`), `libormatejka/clown-platform`
- [x] **Prototyp na `clown-affiliate-shorturl`** (ověří body z kapitoly 9):
  - [x] `extra.clown` s `name`, `extension`, `migrations`
  - [x] Doctrine mapping přes `MappingHelper` v `beforeCompile()`
    (`Clown\Core\DI\EntityMapping::register()`, core 0.3.3)
  - [x] Runtime hook (`AffiliateUrlStartup::register()`) přes `addSetup`.
    Nalezená chyba: hook visel na `Application::onRequest`, který Nette
    spustí až po úspěšném routování, takže `/go/<slug>` (žádná routa ho
    nechytí) vracelo 404 a addon nikdy nefungoval. Přesunuto na
    `onStartup`; stejná oprava v `clown/redirect` (přesměrování ze staré
    víceúrovňové URL)
  - [x] Presenter přes tag `clown.presenterFallback`
  - [x] Odstranit ruční kroky z webu (`doctrine.neon`, `index.php`, stuby)
- [x] Třída pro určení zapnutých addonů (`InstalledAddons`: `installed.json`,
  graf z `require`; `AddonSelection`: opt-out z `platform.addons`), sdílená
  discovery a příkazem pro asset entry
- [x] Discovery v `Bootstrap` přes `Configurator::onCompile`
  (`Platform::create($appDir)->configure($configurator, [...])`)
- [x] Extension `platform` zaregistrovaná jako první
- [x] Opt-out addonů a „výchozí vypnuto“ pro `api`, `webMcp`, `ai`.
  NEON 3 už `on`/`off` nepřevádí na bool, platforma bere obojí
- [x] Přepis pozic menu v konfiguraci (`platform.admin.menuPositions`,
  `AdminMenuRegistry::setPositions()` v core)
- [x] Invalidace cache kontejneru: hash `installed.json` a zapnutých addonů
  jako statický parametr; ověřeno v produkčním režimu
- [x] Přesun z webu do platformy: `RouterFactory`, obecný `SeedCommand`,
  `AssetManifestResolver` (stránka Balíčky je od fáze 3 v core)
- [x] `SeedCommand`: první uživatel je `admin`
- [x] Konzolové příkazy `addons:list` a `clown:assets:entry`
  (`clown:seed` místo `app:seed`)
- [x] `extra.clown` doplnit do všech addonů a smazat zastaralé komentáře o
  ručním mappingu. Názvy: camelCase názvu balíčku (`googleAuth`,
  `frontExtras`, `webMcp`), `clown/cache` je `clownCache`, protože `cache`
  je extension Nette
- [x] Testy platformy (discovery, výběr addonů, čtení konfigurace,
  kompilace kontejneru přes `Configurator` s fixture addony)
- [x] Weby převedené (`clown-web`, `url-shortener`): `Bootstrap`, bez
  `extensions: clownCore`, mappingu a migrací core v `doctrine.neon`, bez
  `app/Router` a `app/Model`, `make seed` volá `clown:seed`

**Hotovo, když:** po `composer require` addonu a `migrate` se objeví jeho
admin sekce, entita i runtime hook bez zásahu do kódu webu, a vypnutý addon
se nezaregistruje.

## Fáze 6: Admin frontend (3.6)

Stav 2026-12-15: hotovo a vydáno: `clown-core-assets 0.1.1`,
`clown/gallery 0.2.3`, `clown/ai 0.2.2`, `clown/platform 0.1.1`, `clown-dev`
(PR #1), oba weby na presetu (smoke test 20/20, v prohlížeči bez chyb JS).
Ověřeno na testovacím webu se
všemi addony: build přes `clown build`, admin e2e 79/79, headless Chromium
na stránkách s TinyMCE, AI a galerií bez chyb JS (editory, AI tlačítka i
mřížka galerie se vykreslí).

- [x] Preset v `clown-core-assets`: `webpack.js` (`createConfig({ rootDir,
  entries })`) s admin entry (`admin/index.js`), pravidly včetně TinyMCE a
  Tailwindem. Preset nese i závislosti buildu a administrace (webpack,
  loadery, Tailwind, jQuery, TinyMCE, Nette forms, datagrid), web má v
  `package.json` jen `@libormatejka/clown-core-assets`. `@source` je jedna
  obecná cesta `vendor/clown/**/*.{latte,php,js}`; CSS s ní preset
  vygeneruje do `assets/.generated/admin.css` ve webu, takže relativní cesty
  počítá od webu
- [x] Admin JS addonů v jejich composer balíčcích (`assets/admin/`),
  `extra.clown.adminEntry`: `clown/gallery` (GalleryManager, bez mrtvého API
  tokenu, API médií v core ověřuje session) a `clown/ai` (AIChat, styl
  gramatické kontroly převedený z SCSS na CSS). Npm balíčky
  `clown-gallery-assets` a `clown-ai-assets` tím přestávají být potřeba
  (archivace s ostatními starými repozitáři ve fázi 8, po potvrzení)
- [x] `clown:assets:entry` generuje entry bez vypnutých addonů (ověřeno:
  vypnutý `ai` v bundlu není). Nalezená chyba platformy: vypnutý addon s
  konfigurační sekcí ve webu (např. API klíče) shodil kompilaci („Found
  section … extension is missing“); platforma teď pod jeho názvem
  zaregistruje prázdného zástupce (`clown/platform 0.1.1`)
- [x] `clown build` v `clown-dev`: `composer install`, `clown:assets:entry`
  (web na platformě), `npm install` (chybí `node_modules`, nebo se změnil
  `package.json`/lock), `npm run build`. Npm dostane přístup k privátním
  `github:` balíčkům přes token z `COMPOSER_AUTH`/`auth.json` (proměnné
  `GIT_CONFIG_*`, nic na disku ani na příkazové řádce)
- [x] Relativní cesta `@source` při symlinkované instalaci: addony jako
  symlink ve `vendor/clown/` (composer `path`) Tailwind projde a import
  `tinymce` z jejich JS se najde (`resolve.modules` s `node_modules` webu)
- [x] Sdílené závislosti se nezdvojí: jQuery, TinyMCE i Nette forms jsou v
  `node_modules` i v bundlu jednou
- [x] `assets/admin.js`, Tailwind shim administrace a `postcss.config.js`
  z webů pryč, `webpack.config.js` jen předá front entry presetu
- [x] Spike variant B/C. Admin CSS jen s core 143,5 KB, se všemi 18 addony
  151,2 KB (+5 %), admin JS +34 KB: větší CSS u B by nevadilo. Web ale
  Node potřebuje dál pro svůj front (`front.js`, `style.css`), takže B by
  Node z webu neodstranila, jen by přidala doručení hotového bundlu do
  `www/` a slučování manifestu. **Rozhodnutí: zůstává varianta A**; znovu
  zvážit ve fázi 7, pokud skeleton front bez Node zvládne

Mimochodem zjištěno (beze změny, chování je stejné jako dřív):
`window.jQuery` je v administraci `undefined`, protože `ProvidePlugin`
přepisuje výraz `window.jQuery` na import modulu. Kód presetu i addonů
jQuery dostává přes import, chyby to nezpůsobuje.

**Hotovo, když:** web nemá žádný vlastní admin JS ani webpack konfiguraci
pro admin a admin addonů funguje jen z jejich balíčků.

## Fáze 7: `clown/web-skeleton` (3.10)

Stav 2026-12-15: hotovo a vydáno: `clown/core 0.3.4`, `clown/platform
0.1.2`, `clown/web-skeleton 0.1.0` (soukromý repozitář
`libormatejka/clown-web-skeleton`, secret `COMPOSER_AUTH`). CI kostry z
GitHubu: jen core i všechny addony, migrace, seed, smoke test 20/20. Ověřeno na testovacím webu z kostry (path zdroje na core 0.3.4 a
platformu 0.1.2): jen core smoke test 20/20 a admin v headless Chromiu bez
chyb JS; po `composer require` všech 18 addonů z GitHubu smoke test 20/20 a
admin e2e 79/79.

- [x] Repozitář `clown/web-skeleton` (`type: project`),
  `libormatejka/clown-web-skeleton`, lokálně `~/projects/clown-web-skeleton`
- [x] `composer.json`: jen `clown/core ^0.3.4` a `clown/platform ^0.1.2`,
  v `repositories` všech 20 clown balíčků, takže `composer require
  clown/<addon>` funguje bez úprav. `composer.lock` kostra nekomituje
- [x] `config/site.neon` (název webu, admin e-mail, addony) a
  `app/Bootstrap.php` s jediným voláním `Platform::boot()`. Výchozí
  konfigurace všech webů je v platformě (`config/web.neon`: console,
  nettrine, `clownCore`, mapping, session, migrace webu); `boot()` nastaví
  Tracy, temp, RobotLoader a `appDir`/`wwwDir` podle kořene webu
  (Configurator je jinak odvodí od `vendor/clown/platform`, stránka Balíčky
  pak nenašla `composer.lock`)
- [x] Front šablony a styly převzaté z `clown-web`, bez názvu webu natvrdo:
  hlavička a patička berou `$webTitle` (nově z `TopBar`/`Footer` v core
  0.3.4)
- [x] Žádný admin kód ani override pod `Admin/`
- [x] Spuštění přes `clown-dev` (`clown init`, `up`, `build`, `make migrate
  seed smoke`); `Makefile` a smoke test odvozují adresu z názvu adresáře
- [x] CI (`.github/workflows/ci.yml`): varianty jen core a všechny addony
  (vč. citlivých, testovací konfigurace `.github/ci/all-addons.neon`),
  MariaDB, migrace, seed, smoke test proti `php -S`; i jednou týdně.
  Checkout musí být s `persist-credentials: false`, jinak hlavička s
  `GITHUB_TOKEN` přebije token pro npm a privátní `clown-core-assets` git
  nenajde
- [x] `composer create-project clown/web-skeleton` z GitHubu do čistého
  adresáře: nainstaluje kostru 0.1.0, core 0.3.4 a platformu 0.1.2,
  `.gitkeep` a spustitelné skripty projdou, `.github` je `export-ignore`

Zjištěno: `clown/front-extras` a `clown/google-auth` jsou zapnuté samy, ale
bez konfigurace (`structuredData`, OAuth klient) se web nesestaví. Jsou to
údaje konkrétního webu, chyba Nette je srozumitelná; README kostry je
vyjmenovává. Možné zlepšení později: výchozí `structuredData` z `WEB.name`.

Varianta B admin frontendu (bez Node ve webu) zůstává zamítnutá: kostra
front s webpackem potřebuje.

**Hotovo, když:** nový web vznikne příkazem `composer create-project`,
spustí se přes `clown-dev` a po přihlášení funguje celá administrace.

## Fáze 8: Znovu postavit weby a rollout (3.11)

Stav 2026-12-15: `clown-web` postavený ze skeletonu. Od kostry se liší jen
názvem a adminem v `config/site.neon`, úvodní stránkou (hero referenčního
webu), popisem v `composer.json`/`package.json`, kontrolou názvu ve smoke
testu, README a `docs/`. `common.neon` a `doctrine.neon` jsou pryč,
`Bootstrap` volá `Platform::boot()`. Lokální databáze beze změny (žádná
nová migrace), smoke test 20/20, admin v headless Chromiu bez chyb JS.

Rozhodnutí 2026-12-15: `url-shortener` se na kostru nepřevádí. Druhým webem
pro ověření rolloutu je testovací web z kostry se všemi 18 addony
(`skeltest`, jen lokálně).

- [x] Z `clown-web` vytáhnout unikátní věci (název a admin do `site.neon`,
  úvodní stránka, `docs/`)
- [x] Postavit `clown-web` ze skeletonu (PR #15)
- [-] ~~Postavit `url-shortener` ze skeletonu~~ (nepřevádí se)
- [x] Smoke test pro oba weby (`clown-web` 20/20, `skeltest` 20/20 a admin
  e2e 79/79)
- [x] Oba weby běží současně, admin je v obou z core (`skeltest` navíc s
  addony)
- [x] Role `editor` na `clown-web` po převodu: stránky, menu, média a profil
  200, uživatelé, log a balíčky 403
- [x] `clown update` v `clown-dev`: `composer update 'clown/*'`, smazání
  `temp/cache`, migrace, build, smoke test; selhaný krok ukončí příkaz s jeho
  názvem, na konci změněné verze clown balíčků z `composer.lock`. Token
  bere i z přihlášeného `gh`
- [x] Seznam webů `clown-dev/sites` (lokální, v `.gitignore`, vzor
  `sites.example`; řádek `cesta [e-mail heslo]` pro smoke test) a `clown
  rollout`: každý web v samostatném procesu, souhrn, kód 1 při chybě.
  Ověřeno: oba weby OK, změna verze se ukáže (`clown/platform 0.1.1 ->
  0.1.2`), špatné heslo skončí `FAIL … v kroku: smoke test`
- [x] **Ověřit celý cyklus:** `clown/core 0.3.5` (dashboard ukazuje verzi
  Clown CMS) → tag → `clown rollout`: `clown-web` i `skeltest`
  `clown/core 0.3.4 -> 0.3.5`, smoke testy prošly, oba dashboardy ukazují
  „Clown CMS 0.3.5“ (2026-12-15)
- [x] Archivované repozitáře (potvrzeno 2026-12-15): `clown-gallery-assets`,
  `clown-ai-assets` (admin JS je v balíčcích), `clown-log` (log je v core),
  `url-shortener` (web se nepřevádí)

Nález: v CI kostry (varianta se všemi addony) vestavěný PHP server občas
spadl při prvním požadavku, který kompiluje DI kontejner. CI teď web před
smoke testem zahřeje a spadlý server spustí znovu.

**Hotovo, když:** weby běží ze skeletonu, jedna změna v balíčku se do všech
dostane jedním `clown rollout` a platí kritéria úspěchu z kapitoly 0 analýzy.

## Fáze 9: Dokumentace a úklid

- [x] `CMS_CORE_ARCHITECTURE.md` přepsaný na stav s platformou (discovery,
  `extra.clown`, presenter fallback místo stubů, migrace, role, preset,
  kostra, rollout); je to teď primární verze, kopie v `collectorboy` je
  historická
- [x] README `clown/platform` (`boot()`, `web.neon`) a `clown/web-skeleton`
- [x] [`POSTUPY.md`](POSTUPY.md): nový web, nový addon, vydání změny a rollout
- [x] `PLATFORM_ANALYSIS.md` označený jako implementovaný

## Kritéria úspěchu (z kapitoly 0 analýzy)

- [x] Změna administrace se dělá na jednom místě a do webů se dostane
  aktualizací balíčku
- [x] Vydaná změna balíčku se do všech webů dostane jedním příkazem
  (`clown rollout`)
- [x] Změna Dockeru se dělá na jednom místě (`clown-dev`)
- [x] Nový web vznikne z tenkého základu a nekopíruje administraci, Docker ani build
- [x] Web nemůže administraci přebít, jen ji nastavit
- [x] Weby běží vedle sebe na jednom vývojovém stroji
- [x] Do administrace lze pustit další uživatele díky rolím

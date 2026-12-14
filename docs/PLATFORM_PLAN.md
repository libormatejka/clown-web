# Plán implementace: clown/platform

Plán navazuje na [`PLATFORM_ANALYSIS.md`](PLATFORM_ANALYSIS.md) (odkazy ve
tvaru „3.5“ znamenají kapitolu analýzy). Zaškrtáváme ho průběžně: úkol se
odškrtne, až je hotový a ověřený.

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

Legenda: `(repozitář)` říká, kde se úkol dělá.

## Fáze 0: Rozhodnutí a příprava

- [x] Autorizace: dvě role (`admin`, `editor`), 3.5
- [x] Základní web: samostatný `clown/web-skeleton`, 3.10
- [ ] Zmergovat PR #2 s analýzou (`clown-web`)
- [ ] Potvrdit doporučení z kapitoly 8:
  - [ ] Doručení Dockeru: checkout `clown-dev`
  - [ ] Platforma: core plus infrastrukturní addony (cache, revisions, front-extras)
  - [ ] Admin JS addonů: v composer balíčku addonu
  - [ ] Admin bundle: začít variantou A, o B/C rozhodnout po spiku
  - [ ] Privátní composer zdroj: odložit

## Fáze 1: `clown-dev` (sdílený Docker, 3.8)

Nezávislé na ostatních fázích, hned řeší kolizi portů a phpMyAdmin.

- [ ] Vytvořit repozitář `clown-dev`
- [ ] Sdílený stack: reverzní proxy (Traefik/Caddy), MariaDB, phpMyAdmin
- [ ] Php image a nginx šablona (převzít z `clown-web/.docker`)
- [ ] Compose fragment pro web: `php` kontejner v sdílené síti, adresa
  `<web>.localhost`
- [ ] Wrapper `clown`: `up`, `down`, `exec`, `build`
- [ ] `clown init`: vytvoří databázi a uživatele pro web a zapíše údaje do
  jeho lokální konfigurace (místo pevného `clownweb_coreonly`)
- [ ] Ověřit adresy `*.localhost` v prostředí WSL2 (prohlížeč i curl)
- [ ] Napojit `clown-web` na `clown-dev`
- [ ] Napojit `url-shortener` na `clown-dev`
- [ ] Odebrat `mariadb`, `phpmyadmin` a `nginx` z `docker-compose.yml` obou webů
- [ ] README `clown-dev`: instalace, přidání nového nástroje, přidání webu

**Hotovo, když:** `clown-web` i `url-shortener` běží současně, jeden
phpMyAdmin vidí obě databáze a nový nástroj lze přidat jen v `clown-dev`.

## Fáze 2: Verze a distribuce (3.9)

Žádný balíček dnes nemá tag ani CI (`clown-core` a `clown-web` nemají
`.github`).

- [ ] Rozhodnout schéma verzí (návrh: `0.x` do dokončení platformy, potom `1.0.0`)
- [ ] Odstranit pevnou cestu `/clown-core` z `repositories` v
  `clown-affiliate-shorturl/composer.json`
- [ ] CI pro `clown-core` (phpunit, phpstan, phpcs)
- [ ] CI pro addony: testy proti aktuálnímu core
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

- [ ] Dashboard přesunout z `clown-web` do core, tag `clown.dashboardWidget`
  pro karty addonů (`clown-core`)
- [ ] Stránka Log aktivit a její menu provider do core (`clown-core`)
- [ ] Tag `clown.presenterFallback` pro presentery addonů, platí pro libovolný
  modul (`clown-core`, 3.3)
- [ ] `PresenterFactory`: pro modul `Admin` fallbacky před mapováním webu,
  mimo `Admin` zůstává přednost webu (`clown-core`, 3.4)
- [ ] Allowlist `clownCore.overridable: [Front/*]`, pokus o override pod
  `Admin/` v debug režimu spadne (`clown-core`, 3.4)
- [ ] Autorizace (`clown-core`, 3.5):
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

## Fáze 8: Znovu postavit weby

- [ ] Z `clown-web` a `url-shortener` vytáhnout unikátní věci: front šablony
  a styly, branding z `common.neon`
- [ ] Postavit `clown-web` ze skeletonu
- [ ] Postavit `url-shortener` ze skeletonu s addonem `clown/affiliate-shorturl`
- [ ] Smoke test (`tools/smoke-test.py`) pro oba weby
- [ ] Ověřit, že oba weby běží současně a admin je v obou stejný
- [ ] Ověřit roli `editor` na obou webech
- [ ] Archivovat staré repozitáře (**po výslovném potvrzení**)

**Hotovo, když:** oba weby běží ze skeletonu a platí kritéria úspěchu z
kapitoly 0 analýzy.

## Fáze 9: Dokumentace a úklid

- [ ] Aktualizovat `CMS_CORE_ARCHITECTURE.md` (stuby, discovery, migrace,
  `extra.clown`, autorizace)
- [ ] README `clown/platform` a `clown/web-skeleton`
- [ ] Postup „přidat nový addon“ a „přidat nový web“
- [ ] `PLATFORM_ANALYSIS.md` označit jako implementováno

## Kritéria úspěchu (z kapitoly 0 analýzy)

- [ ] Změna administrace se dělá na jednom místě a do webů se dostane
  aktualizací balíčku
- [ ] Změna Dockeru se dělá na jednom místě (`clown-dev`)
- [ ] Nový web vznikne z tenkého základu a nekopíruje administraci, Docker ani build
- [ ] Web nemůže administraci přebít, jen ji nastavit
- [ ] Weby běží vedle sebe na jednom vývojovém stroji
- [ ] Do administrace lze pustit další uživatele díky rolím

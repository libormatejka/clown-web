# Clown Web (core-only)

Tahle větev je úmyslně odstrojená na **jen `clown/core`** — žádné content addony, žádná
infrastruktura navíc. Je to výchozí stav pro stavbu webu znovu od nuly, bez balastu z
plné reference (ta je na `main`).

Podrobná architektura Clown CMS (extension points, co je vždy site-specific, provozní
detaily) je v [`docs/CMS_CORE_ARCHITECTURE.md`](docs/CMS_CORE_ARCHITECTURE.md).

Co je nainstalované:

| Balíček | Namespace | Co dává |
|---|---|---|
| `clown/core` | `Clown\Core\` | Admin chrome, routing core, registry rozšiřitelnosti (`AdminMenuRegistry`/`RouteRegistry`/`ContentProviderRegistry`/`TaggableRegistry`/`AdminEntityLinkRegistry`), `TemplateOverrideResolver`, auth extension point (DB login s brute-force ochranou), core entity `User`/`Page`/`Menu`/`MenuItem`/`MediaLibrary`. |

Obsah webu:

- veřejné stránky **O nás** (`/o-nas/`) a **O projektu** (`/o-projektu/`), front vzhled přes
  `app/templates/override/Front/`,
- hlavní menu s odkazy na obě stránky,
- administrace (`/admin/`): Dashboard, Stránky, Menu, Uživatelé, Profil — vše z core, bez
  jediného addonu,
- `Admin:Packages` (`/admin/packages/`, z core) — read-only přehled nainstalovaných `clown/*`
  balíčků z `composer.lock`: na jaké verzi web běží.

## Spuštění

Docker webu je ve sdíleném prostředí [`clown-dev`](https://github.com/libormatejka/clown-dev)
(wrapper `clown`, sdílená MariaDB, phpMyAdmin a proxy). Web sám žádný `docker-compose.yml` nemá.
Potřebujete nainstalovaný `clown-dev` (viz jeho README) a GitHub token s přístupem k privátnímu
repozitáři `libormatejka/clown-core` (`auth.json` v kořeni webu, nebo proměnná `COMPOSER_AUTH`).

```bash
clown init      # databáze clown_web a config/local.neon
clown up
make install
make migrate
make seed        # vypíše přihlašovací údaje admina
make build
```

Web běží na <http://clown-web.localhost>, administrace na <http://clown-web.localhost/admin/>,
phpMyAdmin na <http://phpmyadmin.localhost>. Při jiném portu proxy (`CLOWN_HTTP_PORT` v `clown-dev`)
se k adrese přidává `:<port>`.

Přechod ze starého Dockeru webu: soubory, které vytvořil, patří rootovi. Jednou spusťte
`make fix-perms`. `config/local.neon`, který nevytvořil `clown init`, přepíše až `clown init --force`
(původní uloží do `config/local.neon.bak`).

`make seed` přijímá volby `--email` a `--password` (bez hesla se vygeneruje náhodné).

## Migrace

Schéma zakládají migrace balíčků: `clown/core` (od 0.3.2) i každý addon s entitami mají vlastní
`migrations/` s počáteční migrací. Adresáře migrací zapnutých balíčků přidává do doctrine/migrations
`clown/platform` sama, v `config/doctrine.neon` je jen vlastní složka webu `migrations/` pro změny,
které patří jen webu. `make migrate` (deploy) i `make db` (čistá databáze + seed) tak dají kompletní schéma bez
`schema-tool:create`.

Databázi, která tabulky core už má ze starších migrací webu, počáteční migrace core převezme: nic
nespustí a jen se zapíše jako provedená. Staré záznamy webu (`App\Migrations\Version20261027132202`,
`…150421`, `Version20261120120000`, `Version20261214200000`) pak `migrate` hlásí jako neregistrované;
jednou je smažte:

```bash
for v in Version20261027132202 Version20261027150421 Version20261120120000 Version20261214200000; do
	clown exec php php bin/console migrations:version "App\Migrations\$v" --delete --no-interaction
done
```

## Test

```bash
make smoke EMAIL=admin@clown-web.local PASSWORD=<heslo>   # při jiném portu i URL=http://clown-web.localhost:<port>
```

Smoke test projde veřejné stránky, přihlásí se a načte admin stránky. Kontroluje i obsah odpovědi, protože
Nette při chybě v šabloně často vrací HTTP 200 s Tracy obrazovkou.

## Co patří do webu a co do jádra

Presentery (admin Login/Logout/Page/Menu/MenuItem/User/Dashboard/Profil/Log/Balíčky, front Page/Náhled/Chyby),
jejich šablony, layouty, autentikátor a menu dodává `clown/core`. Router, seed (`clown:seed`), čtení
manifestu webpacku a zapojení addonů dodává `clown/platform`, kterou web zapíná v `app/Bootstrap.php`
(`Platform::create($appDir)->configure(...)`). Web obsahuje jen:

- konfiguraci (`config/`), včetně `clownCore.passwordAuthenticator: true` a sekce `platform:`,
- front assety (`assets/front.js`, `assets/front/css/`). Administraci (admin JS, Tailwind, admin JS
  zapnutých addonů) i pravidla webpacku dodává preset z `@libormatejka/clown-core-assets`;
  `webpack.config.js` mu předá jen front entry,
- případné override šablony a vlastní migrace.

`php bin/console addons:list` vypíše nainstalované addony a jestli jsou zapnuté.

Front lze přepsat šablonami v `app/templates/override/Front/` (např. `Front/@layout.latte`) nebo vlastním
presenterem se stejným názvem (např. `App\Module\Front\Homepage\HomepagePresenter`). Admin je od `clown/core`
0.2 zamčený: šablony pod `override/Admin/` core v debug režimu odmítne výjimkou a admin presentery webu se
nepoužijí. Vlastní admin sekce se dělá jako addon.

## Jak přidat addon

1. `composer require clown/<addon>` + `repositories` blok ve `composer.json`.
2. Konfigurační sekce v `config/common.neon`, pokud ji addon vyžaduje (např. `googleAuth:`,
   `frontExtras:`). Název sekce vypíše `addons:list`.
3. Citlivé addony (`api`, `webMcp`, `ai`) se po instalaci nezapnou samy, zapínají se v
   `config/common.neon`:

   ```neon
   platform:
   	addons:
   		api: on
   ```

4. `make migrate` (založí tabulky addonu jeho migrací).
5. `make build`: `clown build` vygeneruje `assets/.generated/admin-addons.js` s admin JS zapnutých
   addonů (`clown:assets:entry`) a sestaví assety. Po zapnutí nebo vypnutí addonu znovu.
6. `make smoke` pro kontrolu regrese.

Mapping entit, adresář migrací, admin presentery, položky menu i runtime hooky (např. přesměrování
`clown/redirect`) si addon registruje sám, web je nepíše do `doctrine.neon`, `index.php` ani do
`services:`. Pro content addon lze navíc v `services:` přidat `GenericContentProvider('<Type>', '<Label>',
Entity::class, TagEntity::class, '<previewRoutePrefix>', <hasGallery: bool>)` s tagy
`[clown.contentProvider, clown.taggable]`.

Vypnutí bez odinstalace: `platform: addons: <název>: off`. Tabulky a data zůstanou, ale
`migrations:diff` a `orm:schema-tool:update` je pak navrhnou smazat, protože jejich entity nejsou
zaregistrované. Takové návrhy z migrace webu vyškrtněte.

Pořadí položek menu addonů jde přepsat: `platform: admin: menuPositions: <Presenter>: <pozice>`.

Admin presentery addonů (od verze 0.2) se registrují samy, forwarding stuby ve webu nejsou potřeba.

Plný katalog všech balíčků (co dávají, na čem závisí) je na větvi `main` v README.

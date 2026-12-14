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

## Test

```bash
make smoke EMAIL=admin@clown-web.local PASSWORD=<heslo>   # při jiném portu i URL=http://clown-web.localhost:<port>
```

Smoke test projde veřejné stránky, přihlásí se a načte admin stránky. Kontroluje i obsah odpovědi, protože
Nette při chybě v šabloně často vrací HTTP 200 s Tracy obrazovkou.

## Co patří do webu a co do jádra

Presentery (admin Login/Logout/Page/Menu/MenuItem/User/Dashboard/Profil/Log/Balíčky, front Page/Náhled/Chyby),
jejich šablony, layouty, autentikátor a menu dodává `clown/core`. Web obsahuje jen:

- konfiguraci (`config/`), včetně `clownCore.passwordAuthenticator: true`,
- router (`app/Router/RouterFactory.php`) — `CoreRoutes::admin()`/`front()`, žádné addon routy,
- `AssetManifestResolver` (čte manifest webpacku),
- seed příkaz a webpack/Tailwind sestavení assetů.

Front lze přepsat šablonami v `app/templates/override/Front/` (např. `Front/@layout.latte`) nebo vlastním
presenterem se stejným názvem (např. `App\Module\Front\Homepage\HomepagePresenter`). Admin je od `clown/core`
0.2 zamčený: šablony pod `override/Admin/` core v debug režimu odmítne výjimkou a admin presentery webu se
nepoužijí. Vlastní admin sekce se dělá jako addon.

## Jak přidat addon zpátky

1. `composer require clown/<addon>` + `repositories` blok ve `composer.json`.
2. `config/common.neon` — `extensions:` + konfigurační sekce (pokud addon nějaké parametry potřebuje).
3. `config/doctrine.neon` — nový `mapping:` blok (`vendor/clown/<addon>/src/Entity`, namespace `Clown\<Addon>\Entity`).
4. Pro content addon navíc `config/common.neon` `services:` — `GenericContentProvider('<Type>', '<Label>',
   Entity::class, TagEntity::class, '<previewRoutePrefix>', <hasGallery: bool>)` s tagy
   `[clown.contentProvider, clown.taggable]`.
5. Pokud addon má presenter s raw (neautowirovatelným) konstruktorovým parametrem (vzor `AiPresenter`),
   zaregistrovat forwarding stub jako explicitní službu v `services:` se jmenným argumentem.
6. `rm -rf temp/cache` + `make migrate` (nová entita = nová migrace) + `orm:validate-schema --skip-sync`.
7. `make smoke` pro kontrolu regrese.

Plný katalog všech balíčků (co dávají, na čem závisí) je na větvi `main` v README.

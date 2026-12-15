# Clown Web

Referenční web Clown CMS postavený jen na `clown/core` a `clown/platform`, bez addonů. Vznikl z
kostry [`clown/web-skeleton`](https://github.com/libormatejka/clown-web-skeleton) a liší se od ní
jen názvem a nastavením (`config/site.neon`) a úvodní stránkou.

Repozitář je zároveň domovem dokumentace celého systému v [`docs/`](docs/README.md):
architektura v [`docs/CMS_CORE_ARCHITECTURE.md`](docs/CMS_CORE_ARCHITECTURE.md), postupy
(instalace, nový web, nový addon, vydání změny a `clown rollout`) v
[`docs/POSTUPY.md`](docs/POSTUPY.md).

## Co web obsahuje

- veřejné stránky **O nás** (`/o-nas/`) a **O projektu** (`/o-projektu/`) a hlavní menu (vytvoří
  `make seed`),
- vzhled frontu: `app/templates/override/Front/`, `assets/front/css/style.css`,
- administraci `/admin/` z `clown/core`: dashboard, stránky, menu, média, uživatelé a role, profil,
  log aktivit, balíčky (`/admin/packages/`, na jakých verzích web běží).

Vlastní kód web nemá: `app/Bootstrap.php` jen volá `Platform::boot()`, výchozí konfiguraci dodá
`vendor/clown/platform/config/web.neon`.

## Spuštění

Potřebujete nainstalovaný [`clown-dev`](https://github.com/libormatejka/clown-dev) (wrapper
`clown`) a token na soukromé balíčky (`docs/POSTUPY.md`, Instalace systému na nový stroj).

```bash
clown init      # databáze clown_web a config/local.neon
clown up
clown build     # composer install, admin JS addonů, npm install, webpack
make migrate
make seed       # admin admin@clown-web.local, vypíše heslo
```

Web: <http://clown-web.localhost>, administrace <http://clown-web.localhost/admin/>, phpMyAdmin
<http://phpmyadmin.localhost>. Při jiném portu proxy (`CLOWN_HTTP_PORT` v `clown-dev`) se přidává
`:<port>`.

Admin s vlastním heslem: `clown exec php php bin/console clown:seed --email <e-mail> --password <heslo>`.

## Test

```bash
make smoke EMAIL=admin@clown-web.local PASSWORD=<heslo>   # při jiném portu i URL=http://clown-web.localhost:<port>
```

Smoke test projde veřejné stránky, přihlásí se a načte admin stránky. Kontroluje i obsah odpovědi,
protože Nette při chybě v šabloně často vrací HTTP 200 s Tracy obrazovkou.

## Úpravy

| Co | Kde |
|---|---|
| název, admin e-mail pro seed, addony | `config/site.neon` |
| databáze, tajné klíče | `config/local.neon` (zapíše `clown init`, není v gitu) |
| šablony frontu | `app/templates/override/Front/` (např. `Front/@layout.latte`) nebo presenter `App\Module\Front\<Název>\<Název>Presenter` |
| styly a JS frontu | `assets/front/css/`, `assets/front.js` |
| změna schématu jen pro tento web | `migrations/` (`App\Migrations`) |

Administraci web přebít nemůže (šablony pod `override/Admin/` core odmítne); změna administrace
patří do `clown/core` nebo do addonu.

## Addon

```bash
clown exec php composer require clown/<addon>
make migrate
clown build
```

Povinné nastavení některých addonů, zapnutí citlivých (`api`, `webMcp`, `ai`) a vypnutí addonu
popisuje [`docs/POSTUPY.md`](docs/POSTUPY.md) a README kostry. `php bin/console addons:list`
vypíše nainstalované addony a jestli jsou zapnuté.

## Aktualizace

```bash
clown update    # composer update 'clown/*', smazání cache, migrace, build, smoke test
```

Pak commitnout změněný `composer.lock`. Všechny weby najednou: `clown rollout`
(`docs/POSTUPY.md`).

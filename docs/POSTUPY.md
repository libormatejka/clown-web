# Clown CMS: postupy

Postupy krok za krokem: instalace systému, nový web, nový addon, vydání změny
a její rozšíření do webů, lokální vývoj balíčku. Jak jsou části poskládané,
popisuje [`CMS_CORE_ARCHITECTURE.md`](CMS_CORE_ARCHITECTURE.md).

Příkaz `clown` je wrapper z `clown-dev` (v `PATH`, nebo
`~/projects/clown-dev/bin/clown`).

## Instalace systému na nový stroj

1. Potřeba: Docker s pluginem compose v2, bash 4.4+ (Linux, WSL2, macOS s
   novějším bashem), git, Python 3 (smoke testy) a GitHub CLI `gh`
   přihlášené účtem s přístupem k soukromým repozitářům `libormatejka/clown-*`
   (`gh auth login`).
2. Sdílené prostředí:

   ```bash
   git clone git@github.com:libormatejka/clown-dev.git ~/projects/clown-dev
   ln -s ~/projects/clown-dev/bin/clown ~/.local/bin/clown
   cp ~/projects/clown-dev/.env.example ~/projects/clown-dev/.env
   ```

   Když port 80 drží jiný server, v `.env` nastavte `CLOWN_HTTP_PORT=8088`
   (adresy pak jsou `http://<web>.localhost:8088`).
3. Token pro composer a npm (platí pro aktuální shell; nikam se neukládá):

   ```bash
   export COMPOSER_AUTH="{\"github-oauth\":{\"github.com\":\"$(gh auth token)\"}}"
   ```

   `clown update` a `clown rollout` si token z `gh` vezmou samy.
4. Referenční web (nebo jiný existující web):

   ```bash
   git clone git@github.com:libormatejka/clown-web.git ~/projects/clown-web
   cd ~/projects/clown-web
   clown init        # databáze a config/local.neon
   clown up          # sdílený stack (proxy, MariaDB, phpMyAdmin) a kontejner webu
   clown build       # composer install, admin JS addonů, npm install, webpack
   make migrate
   make seed         # vypíše heslo admina
   make smoke EMAIL=admin@clown-web.local PASSWORD=<heslo>
   ```

   Web: `http://clown-web.localhost`, administrace `/admin/`, phpMyAdmin
   `http://phpmyadmin.localhost` (uživatel `root`). První `clown up` sestavuje
   PHP image, trvá několik minut.
5. Seznam webů pro `clown rollout`: `cp ~/projects/clown-dev/sites.example
   ~/projects/clown-dev/sites` a na každý řádek `cesta [e-mail heslo]`
   (admin pro smoke test). Soubor je mimo git.
6. Balíčky stačí klonovat, až na nich budete pracovat
   (`gh repo clone libormatejka/clown-<balíček> ~/projects/clown-<balíček>`);
   weby je berou z GitHubu přes composer.

## Nový web

1. Kostra (PHP a Composer z image clown-dev):

   ```bash
   cd ~/projects
   export COMPOSER_AUTH="{\"github-oauth\":{\"github.com\":\"$(gh auth token)\"}}"
   docker run --rm -u "$(id -u):$(id -g)" -e COMPOSER_AUTH -v "$PWD:/app" -w /app clown-php:8.2 \
   	composer create-project clown/web-skeleton muj-web --no-install \
   	--repository='{"type":"vcs","url":"https://github.com/libormatejka/clown-web-skeleton.git"}'
   cd muj-web && git init
   ```

2. Úpravy:
   - `composer.json`: `name` a `description`,
   - `config/site.neon`: `WEB.name`, `platform.seed.adminEmail`,
   - vzhled: `app/templates/override/Front/`, `assets/front/css/style.css`.
3. Spuštění (adresa `http://muj-web.localhost`, při jiném portu proxy
   `:<port>`):

   ```bash
   clown init && clown up && clown build
   make migrate
   make seed          # vypíše heslo admina
   make smoke EMAIL=<admin e-mail> PASSWORD=<heslo>
   ```

4. Addony: `clown exec php composer require clown/<addon>`, nastavení do
   `config/site.neon` (tajné hodnoty do `config/local.neon`), `make migrate`,
   `clown build`. Které addony chtějí povinné nastavení, je v README kostry a
   vzor v `.github/ci/all-addons.neon` kostry. Citlivé addony (`api`, `webMcp`,
   `ai`) se zapínají a ostatní vypínají v `config/site.neon`:

   ```neon
   platform:
   	addons:
   		api: on
   		blog: off      # tabulky a data zůstanou
   ```

   Po zapnutí nebo vypnutí addonu znovu `clown build`.
5. Commit včetně `composer.lock` a `package-lock.json`, repozitář na GitHubu.
6. Web přidat do seznamu `~/projects/clown-dev/sites` (řádek
   `~/projects/muj-web <admin e-mail> <heslo>`), aby ho zahrnul `clown rollout`.

## Nový addon

Vzorem je malý addon s entitou, např. `clown-blocks`.

1. Repozitář `libormatejka/clown-<addon>` (soukromý) se strukturou:

   ```text
   composer.json          name clown/<addon>, require clown/core ^0.3, extra.clown
   src/DI/Clown<Addon>Extension.php
   src/Entity/            Doctrine entity (atributy)
   src/Admin/             presentery a šablony administrace
   migrations/            Version<YYYYMMDDHHMMSS>.php
   tests/, phpunit.xml.dist, phpstan.neon, qa/phpcs/ruleset.xml
   .github/workflows/ci.yml   stejný soubor jako v ostatních addonech
   ```

2. `extra.clown` v `composer.json`: `name` (název extension a sekce, nesmí
   kolidovat s Nette: `cache`, `http`, `security`…), `extension`,
   `migrations`, případně `adminEntry` (admin JS v `assets/admin/index.js`) a
   `enabledByDefault: false`, pokud addon zpřístupňuje data ven nebo volá
   placené služby.
3. DI extension:
   - `loadConfiguration()`: služby; menu přes provider s tagem
     `ClownCoreExtension::TAG_ADMIN_MENU_ITEM` (`AdminMenuItem` s rolí:
     obsah `Role::Editor`, nastavení a citlivé věci `Role::Admin`); admin
     presenter s tagem `TAG_PRESENTER_FALLBACK` a hodnotou `Admin:<Presenter>`;
     případně `TAG_DASHBOARD_WIDGET`, `TAG_ROUTE`.
   - `beforeCompile()`: `EntityMapping::register($this, '<Namespace>\\Entity', __DIR__ . '/../Entity')`.
   - povinné nastavení jen pro údaje, které addon opravdu nemůže znát
     (`Expect::...->required()`); jinak rozumné výchozí hodnoty.
4. Počáteční migrace: na testovacím webu s nainstalovaným addonem
   `php bin/console migrations:diff`, vygenerovaný soubor přesunout do
   `migrations/` addonu, namespace přepsat na `<Namespace>\Migrations` a
   třídu odvodit od `Clown\Core\Migration\InitialMigration`, pokud má
   převzít existující tabulky. Časová značka v názvu třídy musí být
   pozdější než u migrací balíčků, na které tabulky odkazují
   (`VersionComparator` řadí podle ní).
5. Ověření na testovacím webu: `composer require` (path nebo vcs zdroj),
   `make migrate`, `clown build`, smoke test, administrace v roli admin i
   editor.
6. Secret `COMPOSER_AUTH` v repozitáři (nastavuje vlastník:
   `gh secret set COMPOSER_AUTH -R libormatejka/clown-<addon>`), PR → zelené
   CI → merge → tag `0.1.0`.
7. Zápis do katalogu:
   - `repositories` v `composer.json` kostry (`clown-web-skeleton`), aby šel
     `composer require` bez úprav; CI kostry ho pak sestaví ve variantě se
     všemi addony (povinné nastavení do `.github/ci/all-addons.neon`),
   - katalog v [`CMS_CORE_ARCHITECTURE.md`](CMS_CORE_ARCHITECTURE.md) a
     pořadí vydávání (podle závislostí).

## Vydání změny balíčku a rozšíření do webů

1. Změna ve větvi balíčku, lokálně testy (PHPUnit, PHPStan level 7, phpcs) a
   ověření na testovacím webu.
2. PR do výchozí větve (`main`, u 14 addonů `master`), zelené CI, merge.
3. Tag na výchozí větvi: kompatibilní změna zvedne patch (`0.3.4` → `0.3.5`),
   nekompatibilní minor (`0.4.0`). Anotovaný tag a push:

   ```bash
   git tag -a 0.3.5 -m "clown/core 0.3.5: <co se změnilo>" && git push origin 0.3.5
   ```

   Nekompatibilní změna navíc znamená zvednout omezení (`^0.3` → `^0.4`) v
   balíčcích, které na ní závisí (a vydat je), v kostře a ve webech.
4. Rozšíření do všech webů:

   ```bash
   ~/projects/clown-dev/bin/clown rollout
   ```

   Pro každý web ze seznamu `~/projects/clown-dev/sites`: `composer update
   'clown/*'`, smazání `temp/cache`, migrace, build, smoke test. Souhrn:

   ```text
   clown: rollout: 2/2 webů v pořádku
     ok    clown-web: OK (balíčky: clown/core 0.3.4 -> 0.3.5; smoke test: ok)
   ```

   Selhaný web má v souhrnu krok, kde selhal; ostatní weby se aktualizují dál.
   Jeden web: `clown update` v jeho adresáři.
5. V každém webu commit `composer.lock` (a případně `package-lock.json`),
   PR a merge.

## Lokální vývoj balíčku

Web bere balíčky z GitHubu podle tagů. Neotagovanou změnu balíčku vyzkoušíte
takto:

1. Testy balíčku v PHP image z clown-dev (závislosti z GitHubu podle
   `require`):

   ```bash
   cd ~/projects/clown-<balíček>
   docker run --rm -u "$(id -u):$(id -g)" -e COMPOSER_AUTH -v "$PWD:/app" -w /app clown-php:8.2 sh -c '
   	composer update --no-interaction --no-progress &&
   	vendor/bin/phpunit &&
   	vendor/bin/phpstan analyse --level 7 --memory-limit=1G src tests &&
   	vendor/bin/phpcs --standard=qa/phpcs/ruleset.xml --extensions=php --encoding=utf-8 --tab-width=4 src tests'
   ```

   (`phpstan` přidejte `migrations`, pokud je balíček má.) Stejné kontroly
   pouští CI v GitHubu.
2. Na webu: vytvořte testovací web z kostry (postup Nový web), zkopírujte
   pracovní stav balíčku do `packages/clown-<balíček>` v jeho adresáři
   (kontejner vidí jen adresář webu) a v `composer.json` testovacího webu dejte
   na začátek `repositories`:

   ```json
   {"type": "path", "url": "packages/clown-<balíček>",
    "options": {"symlink": false, "versions": {"clown/<balíček>": "0.3.6"}}}
   ```

   `versions` je verze, kterou balíček dostane po vydání. Pak
   `clown exec php composer update clown/<balíček>`, `make migrate`,
   `clown build`, smoke test a administrace v prohlížeči. Testovací web
   necommitujte, slouží jen k ověření.
3. Teprve potom PR, CI, merge a tag (postup Vydání změny balíčku).


> Jak systém funguje a proč je postavený takhle. Postupy krok za krokem jsou v
> [`POSTUPY.md`](POSTUPY.md), rozcestník v [`README.md`](README.md). Kopie
> tohoto dokumentu v `collectorboy` popisuje stav před platformou a
> neaktualizuje se.

# Clown CMS: architektura

## Co je Clown CMS

Clown CMS je sada Nette/Doctrine balíčků, vzniklá extrakcí z `collectorboy.cz`.
Cíl: weby se staví z balíčků, takže jedna změna v balíčku se jedním příkazem
dostane do všech webů.

| Část | Repozitář | Co dělá |
|---|---|---|
| `clown/core` | `clown-core` | Jádro: administrace (presentery, komponenty, layouty, role), front (stránky, menu, náhled, chyby), registry rozšiřitelnosti, entity `User`, `Page`, `Menu`, `MenuItem`, `MediaLibrary`, `Log`, migrace. Nezávisí na žádném jiném `clown/*` balíčku. |
| `clown/platform` | `clown-platform` | Najde nainstalované addony a zaregistruje je, dodá router, seed, čtení manifestu webpacku, výchozí konfiguraci webu (`config/web.neon`) a `Platform::boot()`. |
| addony `clown/*` | `clown-<addon>` | Samostatné balíčky (18), které core rozšiřují přes registry a tagy, nikdy přes natvrdo zapsané reference. |
| `@libormatejka/clown-core-assets` | `clown-core-assets` | npm preset: webpack konfigurace (`createConfig()`), admin JS, Tailwind a závislosti buildu. |
| `clown/web-skeleton` | `clown-web-skeleton` | Kostra nového webu (`composer create-project`). |
| `clown-dev` | `clown-dev` | Sdílený Docker (proxy, MariaDB, phpMyAdmin, PHP a Node image) a wrapper `clown` včetně `clown update` a `clown rollout`. |
| web | např. `clown-web` | Konkrétní instalace: `composer.json` s výběrem addonů, `config/site.neon`, front šablony a styly, vlastní migrace. |

Web nemá vlastní administraci, Docker, router, seed, mapping entit ani admin
JS. Administraci může nastavit (konfigurace, zapnuté addony, pořadí menu),
ale ne přebít: šablony pod `Admin/` core odmítne.

Žádná GraphQL knihovna nikde není: „resolver“ je vlastní vzor (rozhraní +
implementace injektovaná do presenteru). `clown/generator` (generátor DTO)
je site-specific nástroj, ne součást Clown CMS.

## Hierarchie balíčků

Šipka znamená „potřebuje“: kdo je níž, stojí na tom, co je nad ním. Závislosti
odpovídají `require` v `composer.json` balíčků.

### Vrstvy

```
┌─────────────────────────────────────────────────────────────────┐
│  WEB  (clown-web, nový web z clown/web-skeleton)                │
│  site.neon · šablony frontu · styly · vlastní migrace           │
└───────────────┬───────────────────────────────┬─────────────────┘
                │ composer                      │ npm
                ▼                               ▼
┌───────────────────────────────┐   ┌─────────────────────────────┐
│  clown/platform               │   │  clown-core-assets (npm)    │
│  najde a zapojí addony,       │   │  build administrace:        │
│  router, seed, boot()         │   │  webpack, JS, Tailwind      │
└───────────────┬───────────────┘   └─────────────────────────────┘
                │ zapojí ▼                ▲ přibalí admin JS
┌───────────────────────────────────────────────────────────────┐
│  ADDONY  (18 balíčků, každý volitelný)                        │
└───────────────┬───────────────────────────────────────────────┘
                ▼
┌───────────────────────────────────────────────────────────────┐
│  clown/core   administrace, stránky, menu, uživatelé a role,  │
│               média, log, migrace · nezávisí na ničem         │
└───────────────────────────────────────────────────────────────┘

        vše běží v:  clown-dev  (Docker, příkazy clown)
```

Admin JS addonu (např. `clown/gallery`, `clown/ai`) je přímo v jeho balíčku a
do buildu se dostane, jen když je addon zapnutý.

### Addony podle závislostí

```
                              clown/core
                                  │
   ┌──────────────┬───────────────┼──────────────────┬───────────────┐
   │              │               │                  │               │
 INFRASTRUKTURA   │          OBSAH: ZÁKLAD        JEDNODUCHÝ OBSAH   │
   │              │               │                  │               │
 front-extras     │           taxonomy             redirect          │
 google-auth      │          (štítky,              blocks            │
 affiliate-       │           kategorie)                             │
   shorturl       │               │                                  │
 ai        ⚠      │      ┌────────┴─────────┐                        │
 api       ⚠      │      ▼                  ▼                        │
 webmcp    ⚠      │   gallery           portfolio                    │
                  │      │                                           │
                  │      ├──────────┬───────────┬──────────┐         │
                  │      ▼          ▼           ▼          │         │
                  │   articles     blog      podcast       │         │
                  │                                        │         │
                  └───► revisions ◄────────────────────────┼─────────┘
                        (historie změn)                    │
                              │                            │
                              └──────────┬─────────────────┘
                                         ▼
                                  post   reviews
                         (potřebují gallery i revisions)

   cache: samostatný, nepotřebuje ani core
```

⚠ = citlivý addon (`enabledByDefault: false`): po instalaci je vypnutý, web ho
zapíná výslovně v `site.neon`. Ostatní jsou po instalaci zapnuté samy.

### Úrovně

| Úroveň | Balíčky | Potřebuje |
|---|---|---|
| 0 | `core`, `cache` | nic |
| 1 | `platform`, `taxonomy`, `revisions`, `redirect`, `blocks`, `front-extras`, `google-auth`, `affiliate-shorturl`, `ai`, `api`, `webmcp` | core |
| 2 | `gallery`, `portfolio` | core, taxonomy |
| 3 | `articles`, `blog`, `podcast` | core, taxonomy, gallery |
| 3 | `post`, `reviews` | core, taxonomy, gallery, revisions |

V tomhle pořadí se balíčky vydávají a platforma je ve stejném pořadí zapojuje
do webu. Prakticky:

- `composer require clown/blog` přinese i `taxonomy` a `gallery`.
- Oprava v `core` se týká všech balíčků; oprava v `gallery` jen článků, blogu,
  podcastů, příspěvků a recenzí.

## Verze a distribuce

- Všechny repozitáře jsou soukromé na `github.com/libormatejka/`. PHP balíčky
  se instalují přes composer (`repositories` typu `vcs`), npm preset jako
  `github:` závislost (`#semver:^0.1.1`).
- Semver v řadě `0.x`: kompatibilní změna zvedne patch (`0.3.4` → `0.3.5`),
  nekompatibilní minor (`0.4.0`) a s ní se mění omezení (`^0.3` → `^0.4`) v
  addonech a webech. Vydání = tag `X.Y.Z` na výchozí větvi po zeleném CI.
- Každý PHP balíček má GitHub CI (PHPUnit, PHPStan level 7, PHP_CodeSniffer)
  proti nejnovějším vydaným verzím závislostí, s secretem `COMPOSER_AUTH`.
  Kostra má CI, které z ní postaví web jen s core a se všemi addony.
- Pořadí vydávání sleduje graf závislostí: core; taxonomy, revisions, cache,
  front-extras, redirect, blocks, api, webmcp, ai, google-auth,
  affiliate-shorturl; gallery, portfolio; articles, blog, podcast, post,
  reviews. Platforma po core.

## Katalog balíčků

### Core

`clown/core` (`Clown\Core\`) dodává:

- **Administraci**: login (heslo, brute-force ochrana, OAuth přes providery),
  dashboard s widgety a verzí Clown CMS, stránky, menu a položky menu,
  uživatele, vlastní profil, Media Library, Log aktivit, Balíčky (verze
  `clown/*` z `composer.lock` webu).
- **Role** `admin` a `editor` (`Clown\Core\Auth\Role`, `AdminAuthorizator`):
  každá položka admin menu (`AdminMenuItem`) nese nejnižší roli, která sekci
  smí otevřít. Editor spravuje obsah, admin navíc uživatele, log, balíčky a
  sekce addonů označené `Role::Admin`.
- **Front**: `Front:Homepage`, `Front:Page` (layouty z `clownCore.pageLayouts`),
  náhled obsahu (`Front:Preview`), chybové stránky, komponenty `MetaTags`,
  `Assets`, `TopBar`, `Footer` (obě dostávají `$menuData` a `$webTitle`).
- **Auditní log**: entity `Log`, `LogType`, `EntityLogSubscriber` (loguje
  create/update/delete entit s `Loggable`), `ManualLogService`.
- **Migrace** (`migrations/`) a `Clown\Core\Migration\InitialMigration`
  (převezme existující databázi) a `VersionComparator` (řadí migrace všech
  balíčků podle času v názvu třídy).
- **Rozhraní pro addony**: registry a tagy (viz níže), `EntityMapping`
  (Doctrine mapping z DI extension), typované hodnoty (`WebTitle`,
  `MediaLibraryDir`, `MediaSizes`…).

#### Media Library (`Admin:MediaLibrary`, `/admin/media-library/...`)

Portováno z `collectorboy`, bez GraphQL vrstvy a bez vazby na
Category/Tag/Gallery (viz komentář u `Entity\MediaLibrary::$categoryId`).

- **Jednotlivý upload**: `Admin:MediaLibrary:create` → `CreateMediaLibrary`.
- **Hromadný drag&drop upload**: `Admin:MediaLibrary:createMediaLibraries` →
  `CreateMediaLibraries` + `MediaUploader` (AJAX signály `uploadFile!`,
  `getSessionFiles!`, `removeFile!`; soubory dočasně ve `www/media/temp/` a
  v session, než se formulář odešle). JS (`MediaUploader`) inicializuje admin
  JS presetu (`clown-core-assets/admin/index.js`), web nic nenapojuje.
- **API pro výběr médií** (`MediaModal`, `GalleryManager`):
  `api/v1/media-libraries/` a `api/v1/media-library/<id>` v core, ověřuje
  přihlášení session (`credentials: 'same-origin'`), bez API tokenu.
- **Velikosti náhledů**: `clownCore.mediaSizes` (libovolné názvy →
  `{width, height, quality}`), generují se při uploadu do
  `metaData['sizes']`. Výchozí konfigurace platformy definuje `admin-thumb`
  a `article-thumb`. `MediaUploader` má natvrdo `article-thumb` pro náhled v
  seznamu uploadů; bez něj zobrazí originál.
- **Mazání**: `MediaDeleteService::deleteWithRollback()` soubory před
  smazáním zazálohuje do `backup_{id}_{čas}/`, při chybě je vrátí.

### Platforma

`clown/platform` (`Clown\Platform\`):

- **Discovery addonů**: čte `vendor/composer/installed.json`, vybere balíčky
  s `extra.clown`, seřadí je podle grafu závislostí (`require`) a
  zaregistruje jejich DI extensions. Výběr (zapnuté/vypnuté) se počítá ještě
  před kompilací kontejneru z `platform.addons` v konfiguraci webu.
- **Vypnutý addon** se nezaregistruje, ale pod jeho názvem se přidá prázdná
  extension, takže konfigurační sekce addonu ve webu nevadí.
- **Migrace**: adresáře migrací zapnutých addonů přidá do doctrine/migrations
  s `VersionComparator` z core.
- **Router** (`platform.router: true`): admin routy core, routy addonů
  (`RouteRegistry`), front core s catch-all na konci.
- **Seed** `clown:seed`: admin účet (`platform.seed.adminEmail`), stránky
  O nás / O projektu, hlavní menu.
- **`clown:assets:entry`**: vygeneruje `assets/.generated/admin-addons.js` s
  admin JS (`extra.clown.adminEntry`) zapnutých addonů pro webpack.
- **`addons:list`**: nainstalované addony a jestli jsou zapnuté.
- **`Platform::boot()`** a `config/web.neon`: Tracy, temp, RobotLoader nad
  `app/`, `appDir`/`wwwDir` podle kořene webu, výchozí konfigurace všech webů
  (console, nettrine DBAL/ORM/migrace, `clownCore`, mapping `App\Module`,
  session, cache, migrace webu `App\Migrations` v `migrations/`).
- **Pořadí admin menu**: `platform.admin.menuPositions: {<Presenter>: <pozice>}`.

### Infrastrukturní addony (bez content entity)

| Balíček | Namespace | Závisí na | Co dává |
|---|---|---|---|
| `clown/cache` (`clownCache`) | `Clown\Cache\` | — | `FrontCacheService`/`IFrontCacheService`, `CacheKeys`: obecná front cache bez znalosti konkrétního obsahu. |
| `clown/revisions` | `Clown\Revisions\` | core | `RevisionInterface`, `AbstractRevisionSubscriber`, `RevisionDiffService`, admin komponenta `Revisions`. |
| `clown/front-extras` | `Clown\FrontExtras\` | core | GTM (`GtmEntityProviderRegistry`), strukturovaná data (`SchemaProviderRegistry`), shortcody (`ShortcodeHandlerRegistry` + 5 obecných handlerů), `SearchBox`. **Vyžaduje** `frontExtras.structuredData`. |
| `clown/api` | `Clown\Api\` | core | `BaseApiPresenter`, entity `ApiKey`/`ApiLog`, `ApiKeyAuthenticator`, admin výpis logu. Citlivý, zapíná se výslovně; vyžaduje `api.pepper`, `api.debugMode`. Per-content API presentery nedává. |
| `clown/webmcp` (`webMcp`) | `Clown\WebMcp\` | core | `BaseWebMcpPresenter`, `WebMcpLog`: MCP přes HTTP pro AI nástroje. Citlivý, zapíná se výslovně. |
| `clown/google-auth` (`googleAuth`) | `Clown\GoogleAuth\` | core | `GoogleOAuthLoginProvider`: přihlášení do administrace přes Google. **Vyžaduje** `googleAuth.clientId`, `clientSecret`, `redirectUri`. |
| `clown/ai` | `Clown\Ai\` | core | `AiPresenter`, `GeminiApiService`, admin JS `AIChat` a kontrola gramatiky. Citlivý; vyžaduje `ai.apiKey`, `ai.imageApiKey`. |
| `clown/affiliate-shorturl` (`affiliateShortUrl`) | `Clown\AffiliateShortUrl\` | core | Affiliate krátké odkazy s přesměrováním (hook na `Application::onStartup`). |

### Obsahové addony

| Balíček | Namespace | Závisí na | Entity |
|---|---|---|---|
| `clown/taxonomy` | `Clown\Taxonomy\` | core | `Tag`, `Category` + obecný admin CRUD. |
| `clown/gallery` | `Clown\Gallery\` | core, taxonomy | `Gallery`, `GalleryTag`, `GalleryMediaLibrary`; admin JS `GalleryManager`. |
| `clown/redirect` | `Clown\Redirect\` | core | `Redirect` (301/302, hook na `Application::onStartup`). |
| `clown/blocks` | `Clown\Blocks\` | core | `Block` (vlastní HTML/JS vkládaný přes URL nebo shortcode). |
| `clown/articles` | `Clown\Articles\` | core, taxonomy, gallery | `Article`, `ArticleTag`. |
| `clown/portfolio` | `Clown\Portfolio\` | core, taxonomy | `Portfolio`, `PortfolioTag`. |
| `clown/podcast` | `Clown\Podcast\` | core, taxonomy, gallery | `Podcast`, `PodcastTag`. |
| `clown/blog` | `Clown\Blog\` | core, taxonomy, gallery | `Blog`, `BlogTag`. |
| `clown/post` | `Clown\Post\` | core, taxonomy, gallery, revisions | `Post`, `PostTag`, `PostRevision`. |
| `clown/reviews` | `Clown\Reviews\` | core, taxonomy, gallery, revisions | `Review`, `ReviewTag`, `ReviewRevision`. |

Každý addon s entitami má v `migrations/` počáteční migraci.

### Frontend (npm)

| Balíček | Co dává |
|---|---|
| `@libormatejka/clown-core-assets` | Preset `webpack.js` (`createConfig({ rootDir, entries })`): admin entry (admin JS presetu, vygenerované admin CSS s Tailwindem, admin JS zapnutých addonů), pravidla včetně TinyMCE, manifest do `config/manifest-assets.json`. Nese i závislosti buildu a administrace (webpack, loadery, Tailwind, jQuery, TinyMCE, Nette forms, datagrid); web má v `package.json` jen tento balíček. |
| `@libormatejka/clown-reviews-assets` | Box hodnocení na detailu recenze (front). |
| `@libormatejka/clown-gallery-assets`, `@libormatejka/clown-ai-assets` | Nepoužívané: admin JS galerie a AI je od fáze 6 přímo v composer balíčcích (`assets/admin/`). |

## Jak addon zapadá do platformy

### `extra.clown` v `composer.json` addonu

```json
"extra": {
	"clown": {
		"name": "affiliateShortUrl",
		"extension": "Clown\\AffiliateShortUrl\\DI\\ClownAffiliateShortUrlExtension",
		"migrations": {"namespace": "Clown\\AffiliateShortUrl\\Migrations", "path": "migrations"},
		"adminEntry": "assets/admin/index.js",
		"enabledByDefault": false
	}
}
```

- `name`: název extension, konfigurační sekce i klíč v `platform.addons`.
  Nesmí kolidovat s extensions Nette (`cache`, `http`, `security`…).
- `migrations`, `adminEntry`: volitelné.
- `enabledByDefault: false`: citlivé addony (`api`, `webMcp`, `ai`).
- `required: true`: jen `clown/core`.

### Co si addon registruje sám (ve své DI extension)

- Doctrine mapping svých entit: `EntityMapping::register()` v `beforeCompile()`.
- Admin presentery tagem `clown.presenterFallback` (hodnota = název
  presenteru, např. `Admin:Blog`); web nepotřebuje forwarding stuby.
- Položky admin menu (`clown.adminMenuItem`, `AdminMenuItem` s rolí),
  widgety dashboardu (`clown.dashboardWidget`), routy (`clown.route`).
- Runtime hooky přes `addSetup` na `Application` (např. přesměrování).

Služby s tagy addon přidává v `loadConfiguration()` (vzor: `ClownBlocksExtension`).
Registry je sbírají v `beforeCompile()`, nikdy dřív: v `loadConfiguration()`
ještě nejsou zaregistrované tagy ostatních extensions.

### Extension points core

| Tag (konstanta v `ClownCoreExtension`) | Registry | K čemu |
|---|---|---|
| `clown.adminMenuItem` (`TAG_ADMIN_MENU_ITEM`) | `AdminMenuRegistry` | Položky admin sidebaru včetně role a pozice. |
| `clown.presenterFallback` (`TAG_PRESENTER_FALLBACK`) | `PresenterFactory` | Presenter addonu pod názvem modulu core (`Admin:X`); obsazený název je chyba. |
| `clown.dashboardWidget` (`TAG_DASHBOARD_WIDGET`) | `DashboardWidgetRegistry` | Statistiky a karty posledního obsahu na dashboardu, filtrované podle role. |
| `clown.route` (`TAG_ROUTE`) | `RouteRegistry` | Routy addonů, skládají se před front catch-all `<slug>/`. |
| `clown.contentProvider` (`TAG_CONTENT_PROVIDER`) | `ContentProviderRegistry` | Obecný přístup k content entitě (`GenericContentProvider`), používá ho `Front:Preview`. |
| `clown.taggable` (`TAG_TAGGABLE`) | `TaggableRegistry` | Počty použití štítku v `Admin:Tag`. |
| `clown.adminEntityLink` (`TAG_ADMIN_ENTITY_LINK`) | `AdminEntityLinkRegistry` | Entita → admin route (odkazy „zobrazit“ v logu). |
| `clown.authenticator` (`TAG_AUTHENTICATOR`) | `AuthenticatorPipeline` | Další způsoby přihlášení (heslo zapíná `clownCore.passwordAuthenticator`). |
| `clown.oauthLoginProvider` (`TAG_OAUTH_LOGIN_PROVIDER`) | `OAuthLoginProviderRegistry` | OAuth providery (`clown/google-auth`). |

Registry v addonech (řeší problém jen toho addonu):

| Tag | Registry | Balíček |
|---|---|---|
| `clown.galleryUsageChecker` | `GalleryUsageCheckerRegistry` | `clown/gallery`: používá galerii nějaký obsah? (před smazáním) |
| `clown.gtmEntityProvider` | `GtmEntityProviderRegistry` | `clown/front-extras`: GTM data podle presenteru |
| `clown.schemaProvider` | `SchemaProviderRegistry` | `clown/front-extras`: JSON-LD podle typu stránky |
| `clown.shortcodeHandler` | `ShortcodeHandlerRegistry` | `clown/front-extras`: shortcody v obsahu |

Jednodušší vzor pro „nejvýš jednu implementaci na webu“: nullable autowired
rozhraní bez registru (`IArticleCacheInvalidator`, `IPostCacheInvalidator`,
`IReviewCacheInvalidator`); web dodá třídu, Nette ji autowiruje.

Typované hodnoty místo skalárních parametrů (`WebTitle`, `MediaLibraryDir`,
`MediaLibraryPath`, `MediaSizes`, `ApiPepper`, `ApiDebugMode`): autowirovatelné
odkudkoli bez registrace u každého konzumenta.

## Web

Nový web vzniká z kostry (postup v [`POSTUPY.md`](POSTUPY.md)). Obsahuje:

| Soubor | K čemu |
|---|---|
| `composer.json` | `clown/core`, `clown/platform`, vybrané addony; `repositories` všech clown balíčků |
| `config/site.neon` | název (`WEB.name`), admin e-mail pro seed, `platform.addons`, nastavení addonů |
| `config/local.neon` | databáze a tajné klíče (zapíše `clown init`, není v gitu) |
| `app/Bootstrap.php` | `Platform::create($rootDir)->boot([site.neon, local.neon])` |
| `app/templates/override/Front/` | šablony frontu (allowlist `clownCore.overridable`, výchozí `Front/*`) |
| `assets/front.js`, `assets/front/css/` | front; `webpack.config.js` předá entry presetu |
| `migrations/` | migrace jen tohoto webu (`App\Migrations`) |
| `tools/smoke-test.py` | smoke test veřejných i admin stránek |

Front jde přepsat i vlastním presenterem se stejným názvem
(`App\Module\Front\Homepage\HomepagePresenter`). Administraci ne: šablony pod
`override/Admin/` core v debug režimu odmítne výjimkou, vlastní admin sekce se
dělá jako addon.

### Co zůstává vždy na webu

- **Per-content API/WebMcp presentery** (Article/Post/Review/…):
  `clown/api` a `clown/webmcp` o content addonech nevědí (obrácená závislost).
- **Content providery** pro náhled a počty štítků: `GenericContentProvider(...)`
  v `services:` s tagy `clown.contentProvider` a `clown.taggable`, pokud je
  web potřebuje.
- **Cache providery** (`ArticleCacheProvider` apod.): addon dává jen rozhraní.
- **Branding a přístupové údaje**: `WEB.name`,
  `frontExtras.structuredData` (doména, organizace, sociální sítě), GTM ID,
  Google OAuth, API klíče. Vždy konfigurace webu, nikdy v balíčku.

## Migrace

- Schéma zakládají migrace balíčků: `clown/core` i každý addon s entitami má v
  `migrations/` počáteční migraci. Web má v `migrations/` jen své vlastní
  (`App\Migrations`). Platforma přidá adresáře migrací zapnutých addonů sama.
- `VersionComparator` z core řadí migrace všech balíčků podle časové značky v
  názvu třídy (bez namespace). Bez něj by na čisté databázi běžela migrace
  `article` před `gallery` a spadla na cizím klíči. Nová migrace balíčku proto
  musí mít časovou značku pozdější než migrace balíčků, na které odkazuje.
- `InitialMigration`: na čisté databázi založí tabulky; databázi, kde už jsou
  **všechny** tabulky migrace, převezme bez SQL a zapíše se jako provedená; při
  části tabulek skončí chybou a nic nezmění. (`skipIf` nestačí: přeskočenou
  migraci `doctrine/migrations` nezapíše.)
- Počáteční migrace jsou po nasazení prvního produkčního webu zmrazené, oprava
  jde jen další migrací.
- Vypnutý addon nechá tabulky i data. `migrations:diff` a `orm:schema-tool:update`
  je pak navrhnou smazat (entity nejsou zaregistrované); takové návrhy z migrace
  webu vyškrtnout.

## Rozšíření změny do webů

1. Změna v balíčku → PR → zelené CI → merge → tag (patch při kompatibilní
   změně).
2. `clown rollout` v `clown-dev`: pro každý web ze seznamu `sites`
   `composer update 'clown/*'`, smazání `temp/cache`, migrace, build, smoke
   test. Souhrn ukáže, které verze se změnily a jestli smoke test prošel.
3. Změněný `composer.lock` se commitne v každém webu.

Podrobně v [`POSTUPY.md`](POSTUPY.md).

## Provozní detaily

- **Token na privátní balíčky**: composer bere `COMPOSER_AUTH`, `auth.json`
  webu, nebo (u `clown update`) token přihlášeného `gh`. npm instaluje preset
  přes git; `clown build` mu předá token v proměnných `GIT_CONFIG_*` (nic na
  disku). V GitHub Actions musí být checkout s `persist-credentials: false`,
  jinak hlavička s `GITHUB_TOKEN` přebije token v URL.
- **`temp/cache`** se musí smazat po změně DI konfigurace nebo přesunu entity
  (Nette/Doctrine jinak tiše použijí starý kontejner a metadata). `clown
  update` to dělá sám.
- **Práva souborů**: kontejner `clown-dev` běží pod uid vývojáře, soubory
  (`vendor/`, `temp/`, `node_modules/`, `www/media/`) patří jemu. Jen
  pozůstatky starého Dockeru webu (root) opraví `make fix-perms`.
- **PHP image** v `clown-dev` má `gd` (náhledy v Media Library) a `intl`.
- **phpcs** vyžaduje `--tab-width=4`, jinak hlásí odsazení u každého souboru
  s taby.
- **Víceslovné presentery v URL jsou s pomlčkou**: `MediaLibrary` →
  `/admin/media-library/` (ne `medialibrary`, ne `mediaLibrary`).
- **NEON 3** čte `on`/`off` jako řetězce; platforma je u `platform.addons`
  převádí.
- **TinyMCE content CSS** nesmí jít přes `MiniCssExtractPlugin`
  (`TinymceEditor` volá na importu `.toString()`); preset pro ně má pravidlo
  `asset/source`. Kdo upravuje `webpack.js` presetu, musí to zachovat, jinak
  spadne celý admin JS.
- **`Application::onRequest`** se u neroutovaných cest nevolá; hooky, které
  mají zachytit i neexistující URL (přesměrování), patří do `onStartup`.

## Rozhodnutí a jejich důvody

| Rozhodnutí | Proč | Kdy změnit |
|---|---|---|
| Společný kód v balíčcích, web jen nastavení a vzhled | Weby dřív byly kopie (46 z 51 souborů stejných); oprava se musela dělat v každém. | — |
| Core nezávisí na žádném addonu ani na Dockeru a buildu | Core jde použít samo; obrácená závislost by svázala všechno se vším. | — |
| Admin addonu patří k addonu, ne do platformy | Addon s entitou musí jít použít bez zásahu do platformy. | — |
| Discovery addonů z `installed.json` s možností vypnutí | Po `composer require` netřeba měnit kód; vypnutí brání tomu, aby tranzitivní addon bez vědomí webu přidal sekce do administrace. | — |
| Citlivé addony (`api`, `webMcp`, `ai`) jsou po instalaci vypnuté | Zpřístupňují data ven nebo volají placené služby. | — |
| Administraci web nepřebíjí | Admin má být ve všech webech stejný; jinak se rozejde a oprava se nedostane všude. | — |
| Dvě role, `admin` a `editor` | Do administrace chodí další lidé; jemnější model jde přidat později bez přepisu. | Až bude potřeba víc rolí. |
| Samostatný `clown/web-skeleton` místo šablony v platformě | Composer balíček nemůže být zároveň knihovna a šablona projektu. Kostra je tenká, logika je v platformě. | — |
| Admin build ve webu (preset v `clown-core-assets`, varianta A) | Web potřebuje Node kvůli vlastnímu frontu; hotový admin bundle (B) by Node neodstranil. Admin CSS se všemi addony je jen o 5 % větší. | Až bude web bez vlastního JS a CSS. |
| Admin JS addonu v jeho composer balíčku | Odpadá druhý správce balíčků a samostatné npm repozitáře. | — |
| Docker v `clown-dev` (checkout, `git pull`), ne publikovaný image | Pro lokální vývoj stačí; image potřebuje registry a CI. | Při produkčním nasazení v Dockeru. |
| Verze `0.x` (od `0.1.0`), `1.0.0` až po ustálení API | Platforma přinesla několik nekompatibilních změn core; `0.x` to říká otevřeně. | Až se API core ustálí. |
| Bez privátního composer zdroje (`vcs` repozitáře + token) | Kostra má `repositories` všech balíčků, token se řeší jednou. | Až bude webů víc (Private Packagist, Satis). |
| Rollout příkazem `clown rollout`, ne Dependabot/Renovate | Wrapper už úkoly v kontejneru webu spouští, rollout je jejich posloupnost. | Až budou mít weby CI a produkční nasazení. |
| `url-shortener` se na kostru nepřevádí (archivován) | Rozhodnutí vlastníka 2026-12-15. | — |

## Rizika a známá omezení

- **Chyba v platformě nebo core se projeví ve všech webech najednou.** Proto
  CI balíčků, CI kostry (týdně i se všemi addony) a smoke test při rolloutu.
- **Kostra po vytvoření webu zastarává**: web se s ní nesynchronizuje. Proto je
  tenká a logika je v platformě.
- **Neviditelná registrace se hůř ladí.** `php bin/console addons:list` ukáže,
  které addony jsou nainstalované a zapnuté; po změně konfigurace smazat
  `temp/cache`.
- **Addony s povinným nastavením** (`front-extras`, `google-auth`, `api`, `ai`)
  bez něj web nesestaví; chyba Nette je srozumitelná, vzor nastavení je v
  `.github/ci/all-addons.neon` kostry.
- **`clown-dev` je samostatný repozitář**: nový vývojář ho instaluje navíc a
  aktualizuje zvlášť (`git pull`), ne přes composer.
- **CI kostry**: vestavěný PHP server občas spadne na prvním požadavku, který
  kompiluje DI kontejner; workflow web před smoke testem zahřeje a server
  případně spustí znovu.

## Kde hledat víc

- [`POSTUPY.md`](POSTUPY.md): instalace, nový web, nový addon, vydání a rollout.
- README v `clown-platform`, `clown-web-skeleton` a `clown-dev`.
- Návrh a plán zavádění platformy: v historii gitu
  (`docs/PLATFORM_ANALYSIS.md`, `docs/PLATFORM_PLAN.md`, odstraněné po
  dokončení 2026-12-15).
- `collectorboy/docs/archive/CMS_CORE_MIGRATION_PLAN.md`: historie extrakce.

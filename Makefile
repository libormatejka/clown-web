# Docker je v clown-dev (wrapper `clown`, viz jeho README). Tady jsou jen zkratky pro tento web.
# Wrapper musí být v PATH, nebo: make up CLOWN=~/projects/clown-dev/bin/clown
CLOWN ?= clown
PHP = $(CLOWN) exec php
CONSOLE = $(PHP) php bin/console

# Adresa webu pro smoke test: clown-dev ho vystaví na <název adresáře>.localhost.
# Při jiném portu proxy než 80: make smoke URL=http://muj-web.localhost:8088
URL ?= http://$(notdir $(CURDIR)).localhost

.PHONY: up down install migrate seed build smoke fix-perms exec\:php exec\:node init db-drop db-create db-load db clean-all clean-temp clean-log clean-tempMedia

up:
	$(CLOWN) up

down:
	$(CLOWN) down

# Privátní balíčky potřebují GitHub token: auth.json v kořeni webu, nebo
# COMPOSER_AUTH='{"github-oauth":{"github.com":"..."}}' make install (wrapper ho předá do kontejneru)
install:
	$(PHP) composer install --no-interaction

migrate:
	$(CONSOLE) migrations:migrate --no-interaction

seed:
	$(CONSOLE) clown:seed

build:
	$(CLOWN) build

smoke:
	python3 tools/smoke-test.py $(EMAIL) $(PASSWORD) $(URL)

# Kontejner běží pod uid vývojáře, takže oprava práv je potřeba jen pro soubory ze starého
# Dockeru webu (vlastník root nebo uid 82).
fix-perms:
	$(CLOWN) exec --root php chown -R www-data:www-data vendor node_modules temp log www/media www/assets

# Vstup do PHP kontejneru
exec\:php:
	$(PHP) sh

# Vstup do Node kontejneru
exec\:node:
	$(CLOWN) exec node sh

# Spustí celý projekt znovu od nuly: databáze z clown init, závislosti, assety, schéma a seed
init:
	$(CLOWN) init
	$(CLOWN) up
	$(CLOWN) build
	$(MAKE) db

#DB
db-drop:
	$(CONSOLE) orm:schema-tool:drop --force --full-database

db-create:
	$(CONSOLE) migrations:migrate --no-interaction

db-load:
	$(CONSOLE) clown:seed

db:
	$(MAKE) db-drop
	$(MAKE) db-create
	$(MAKE) db-load

clean-all:
	$(MAKE) clean-temp
	$(MAKE) clean-log
	$(MAKE) clean-tempMedia

clean-temp:
	$(PHP) sh -c 'rm -rf temp && mkdir temp'

clean-log:
	$(PHP) sh -c 'rm -rf log && mkdir log'

clean-tempMedia:
	$(PHP) sh -c 'rm -rf www/media/temp && mkdir www/media/temp'

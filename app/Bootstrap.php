<?php declare(strict_types = 1);

namespace App;

use Clown\Platform\Platform;
use Nette\Bootstrap\Configurator;

class Bootstrap
{

	/**
	 * Tracy, temp, RobotLoader nad app/, nalezené addony a výchozí konfiguraci
	 * (vendor/clown/platform/config/web.neon) nastaví platforma.
	 */
	public static function boot(): Configurator
	{
		$rootDir = dirname(__DIR__);

		return Platform::create($rootDir)->boot([
			$rootDir . '/config/site.neon',
			$rootDir . '/config/local.neon',
		]);
	}

}

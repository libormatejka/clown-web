<?php

declare(strict_types=1);

namespace App\Migrations;

use Doctrine\DBAL\Schema\Schema;
use Doctrine\Migrations\AbstractMigration;

/**
 * Role uživatele (Clown\Core\Entity\User::$role, clown/core 0.3). Stávající uživatelé dostanou výchozí
 * `admin`: do zavedení rolí smeli všechno, takže si práva ponechají a web nezůstane bez správce.
 */
final class Version20261214200000 extends AbstractMigration
{
    public function getDescription(): string
    {
        return 'Sloupec role v tabulce user (admin, editor)';
    }

    public function up(Schema $schema): void
    {
        $this->addSql("ALTER TABLE user ADD role VARCHAR(20) DEFAULT 'admin' NOT NULL");
    }

    public function down(Schema $schema): void
    {
        $this->addSql('ALTER TABLE user DROP role');
    }
}

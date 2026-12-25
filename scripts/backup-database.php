<?php

use Illuminate\Contracts\Console\Kernel;
use Illuminate\Support\Facades\DB;

// Invoked by deploy.sh with the current production checkout.
$appPath = $argv[1] ?? exit(2);
require $appPath.'/vendor/autoload.php';
$app = require $appPath.'/bootstrap/app.php';
$app->make(Kernel::class)->bootstrap();

$config = DB::connection()->getConfig();
umask(0077);
$directory = dirname(dirname($appPath)).'/backups/alfar-hris';
// Keep backup outside the web root and restrict access to the deployment user.
$home = getenv('HOME');
if (is_string($home) && $home !== '') {
    $directory = $home.'/backups/alfar-hris';
}
if (! is_dir($directory) && ! mkdir($directory, 0700, true)) {
    throw new RuntimeException('Cannot create backup directory.');
}
$basename = $directory.'/pre-deploy-'.date('Ymd-His').'-'.bin2hex(random_bytes(4));

if ($config['driver'] === 'sqlite') {
    $path = $basename.'.sqlite';
    $pdo = DB::connection()->getPdo();
    $pdo->exec('VACUUM INTO '.$pdo->quote($path));
} else {
    $environment = getenv();
    $path = $basename.'.sql';
    if ($config['driver'] === 'mysql' || $config['driver'] === 'mariadb') {
        $command = ['mysqldump', '--single-transaction', '--quick', '--skip-lock-tables', '--no-tablespaces',
            '--user='.$config['username'], '--host='.$config['host'], '--port='.($config['port'] ?? 3306)];
        if (! empty($config['unix_socket'])) {
            $command[] = '--socket='.$config['unix_socket'];
        }
        $command[] = $config['database'];
        $environment['MYSQL_PWD'] = (string) $config['password'];
    } elseif ($config['driver'] === 'pgsql') {
        $command = ['pg_dump', '--no-password', '--host='.$config['host'], '--port='.($config['port'] ?? 5432),
            '--username='.$config['username'], '--dbname='.$config['database']];
        $environment['PGPASSWORD'] = (string) $config['password'];
    } else {
        throw new RuntimeException('Database backup driver is unsupported.');
    }
    $process = proc_open($command, [0 => ['file', '/dev/null', 'r'], 1 => ['file', $path, 'w'], 2 => STDERR], $pipes, null, $environment);
    if (! is_resource($process) || proc_close($process) !== 0) {
        throw new RuntimeException('Database backup command failed.');
    }
}

if (! is_file($path) || filesize($path) === 0) {
    throw new RuntimeException('Database backup is empty.');
}
echo 'Database backup completed ('.filesize($path)." bytes).\n";

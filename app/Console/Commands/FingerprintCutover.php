<?php

namespace App\Console\Commands;

use App\Services\Access;
use App\Services\AttendanceDevicePolicy;
use Illuminate\Console\Command;
use Illuminate\Support\Facades\DB;
use Illuminate\Support\Str;

class FingerprintCutover extends Command
{
    protected $signature = 'alfar:fingerprint-cutover {--apply : Revoke noncompliant device credentials after the approved pilot}';

    protected $description = 'Inventory and retire legacy attendance devices while preserving their history';

    public function handle(): int
    {
        $devices = DB::table('devices')->get();
        $compliant = $devices->filter(fn ($device) => AttendanceDevicePolicy::compliant($device));
        $legacy = $devices->reject(fn ($device) => AttendanceDevicePolicy::compliant($device));
        $this->info('P208 terdaftar: '.$compliant->count().'; perangkat lama: '.$legacy->count());

        if (! $this->option('apply')) {
            return self::SUCCESS;
        }
        if (! AttendanceDevicePolicy::strict() || ! $compliant->contains(fn ($device) => $device->active && $device->last_sync_at !== null)) {
            $this->error('Aktifkan kebijakan melalui deployment setelah pilot P208 berhasil.');

            return self::FAILURE;
        }

        DB::transaction(function () {
            foreach (DB::table('devices')->where('active', true)->orderBy('id')->lockForUpdate()->get() as $device) {
                if (! AttendanceDevicePolicy::compliant($device)) {
                    DB::table('devices')->where('id', $device->id)->update([
                        'active' => false,
                        'token_hash' => hash('sha256', Str::random(80)),
                        'updated_at' => now(),
                    ]);
                    Access::audit(null, 'device.cutover', 'device:'.$device->id, ['active' => true], ['active' => false], 'Cutover fingerprint Solution P208');
                }
            }
        });

        $this->info('Perangkat lama aktif dinonaktifkan dan token dicabut.');

        return self::SUCCESS;
    }
}

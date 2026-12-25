<?php

namespace App\Services;

class AttendanceDevicePolicy
{
    public const VENDOR = 'Solution';

    public const MODEL = 'P208';

    public static function strict(): bool
    {
        return (bool) config('attendance.fingerprint_only');
    }

    public static function compliant(\stdClass $device): bool
    {
        return $device->type === 'fingerprint'
            && $device->vendor === self::VENDOR
            && $device->model === self::MODEL
            && filled($device->serial_number);
    }

    public static function requireLegacyMethods(): void
    {
        abort_if(self::strict(), 403, 'Absensi reguler menggunakan fingerprint Solution P208.');
    }
}

<?php

namespace App\Http\Controllers\Alfar;

use App\Http\Controllers\Controller;
use App\Services\Access;
use Illuminate\Http\Request;
use RuntimeException;
use Symfony\Component\HttpFoundation\BinaryFileResponse;
use Throwable;
use ZipArchive;

class AttendanceBridgeController extends Controller
{
    public function download(Request $request, Access $access): BinaryFileResponse
    {
        abort_unless(in_array('all', $access->grants($request->user(), 'devices.manage'), true), 403);

        // Package only the versioned distribution files, never local tokens, config or outboxes.
        $files = [
            'README.md',
            'bridge.py',
            'config.example.json',
            'diagnose.ps1',
            'install.ps1',
            'tests/test_bridge.py',
        ];
        $path = tempnam(sys_get_temp_dir(), 'alfar-bridge-');
        if ($path === false) {
            throw new RuntimeException('Paket bridge tidak dapat dibuat.');
        }

        try {
            $archive = new ZipArchive;
            if ($archive->open($path, ZipArchive::CREATE | ZipArchive::OVERWRITE) !== true) {
                throw new RuntimeException('Paket bridge tidak dapat dibuka.');
            }

            try {
                foreach ($files as $file) {
                    if (! $archive->addFile(base_path('attendance-bridge/'.$file), 'attendance-bridge/'.$file)) {
                        throw new RuntimeException('File paket bridge tidak dapat dibaca.');
                    }
                }
            } finally {
                $closed = $archive->close();
            }

            if (! $closed) {
                throw new RuntimeException('Paket bridge gagal disimpan.');
            }

            clearstatcache(true, $path);

            return response()->download($path, 'Alfar-Attendance-Bridge-Windows.zip', [
                'Content-Type' => 'application/zip',
                'Cache-Control' => 'private, no-store',
            ])->deleteFileAfterSend(true);
        } catch (Throwable $error) {
            unlink($path);
            throw $error;
        }
    }
}

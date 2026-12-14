<?php
/**
 * Puente entre la herramienta de diseño fotovoltaico y PVGIS (Centro Común de Investigación, Comisión Europea).
 *
 * PVGIS no acepta consultas hechas desde una página web (CORS), pero sí desde un servidor.
 * Este archivo hace la consulta desde el servidor de navalmotor.com y le devuelve el resultado a la herramienta.
 *
 * Instalación: subir este archivo a la misma carpeta que diseno-fv-bluetti.html.
 * Requisitos: PHP 7.4 o superior con salida a internet por HTTPS (cURL o allow_url_fopen).
 * La herramienta lo detecta sola: si está, muestra «Calcular con PVGIS»; si no, sigue con la descarga de archivos.
 *
 * Solo permite las consultas que usa la herramienta (PVcalc, tmy y printhorizon) con parámetros numéricos,
 * guarda las respuestas 30 días para no repetir consultas y limita las consultas diarias por IP.
 */
declare(strict_types=1);

const DAILY_LIMIT = 300;   // consultas nuevas por IP y por día (las guardadas no cuentan)
const CACHE_DAYS  = 30;
const TIMEOUT     = 45;

header('Content-Type: application/json; charset=utf-8');
header('Cache-Control: no-store');
header('X-Content-Type-Options: nosniff');

function out(int $code, array $data): void {
    http_response_code($code);
    echo json_encode($data, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES);
    exit;
}

if (($_SERVER['REQUEST_METHOD'] ?? 'GET') !== 'GET') out(405, ['error' => 'Solo se aceptan consultas GET.']);
if (isset($_GET['ping'])) out(200, ['ok' => true, 'servicio' => 'pvgis', 'version' => '3']);

$upstream = getenv('PVGIS_UPSTREAM') ?: 'https://re.jrc.ec.europa.eu/api/v5_3/';
$allowed = [
    'PVcalc' => ['lat', 'lon', 'peakpower', 'loss', 'angle', 'aspect', 'optimalangles', 'usehorizon', 'userhorizon', 'pvtechchoice', 'mountingplace'],
    'tmy'    => ['lat', 'lon', 'usehorizon', 'userhorizon'],
    'printhorizon' => ['lat', 'lon'],
];
$tool = (string)($_GET['tool'] ?? '');
if (!isset($allowed[$tool])) out(400, ['error' => 'Consulta no permitida.']);

$q = [];
foreach ($allowed[$tool] as $k) {
    if (!isset($_GET[$k]) || $_GET[$k] === '') continue;
    $v = (string)$_GET[$k];
    if ($k === 'pvtechchoice') {
        if (!in_array($v, ['crystSi', 'crystSi2025'], true)) out(400, ['error' => 'Tecnología no válida.']);
    } elseif ($k === 'mountingplace') {
        if (!in_array($v, ['free', 'building'], true)) out(400, ['error' => 'Montaje no válido.']);
    } elseif ($k === 'userhorizon') {
        if (!preg_match('/^\d{1,2}(\.\d{1,2})?(,\d{1,2}(\.\d{1,2})?){1,359}$/', $v)) out(400, ['error' => 'Horizonte no válido.']);
    } elseif (!preg_match('/^-?\d{1,4}(\.\d{1,6})?$/', $v)) {
        out(400, ['error' => "Valor no válido en «{$k}»."]);
    }
    $q[$k] = $v;
}
if (!isset($q['lat'], $q['lon'])) out(400, ['error' => 'Faltan la latitud y la longitud.']);
if (abs((float)$q['lat']) > 90 || abs((float)$q['lon']) > 180) out(400, ['error' => 'Coordenadas fuera de rango.']);
if ($tool === 'PVcalc') {
    $q['peakpower'] = $q['peakpower'] ?? '1';
    $q['loss'] = $q['loss'] ?? '14';
    $q['pvtechchoice'] = $q['pvtechchoice'] ?? 'crystSi2025';
    $q['mountingplace'] = $q['mountingplace'] ?? 'free';
}
$q['outputformat'] = 'json';
ksort($q);
$qs = http_build_query($q);

$dir = rtrim(sys_get_temp_dir(), '/\\') . '/pvgis_navalmotor';
if (!is_dir($dir)) @mkdir($dir, 0700, true);
$cacheFile = $dir . '/c_' . hash('sha256', $tool . '?' . $qs) . '.json';
if (is_file($cacheFile) && filemtime($cacheFile) > time() - CACHE_DAYS * 86400) {
    readfile($cacheFile);
    exit;
}

// Límite diario por IP
$ip = (string)($_SERVER['REMOTE_ADDR'] ?? 'desconocida');
$limFile = $dir . '/l_' . hash('sha256', $ip . '|' . date('Y-m-d'));
$n = is_file($limFile) ? (int)@file_get_contents($limFile) : 0;
if ($n >= DAILY_LIMIT) out(429, ['error' => 'Se alcanzó el límite diario de consultas. Probá mañana o usá la descarga de archivos.']);
@file_put_contents($limFile, (string)($n + 1), LOCK_EX);
if (mt_rand(1, 40) === 1) {
    foreach (glob($dir . '/l_*') ?: [] as $f) if (filemtime($f) < time() - 2 * 86400) @unlink($f);
    foreach (glob($dir . '/c_*') ?: [] as $f) if (filemtime($f) < time() - CACHE_DAYS * 86400) @unlink($f);
}

$url = $upstream . $tool . '?' . $qs;
$body = false;
$code = 0;
if (function_exists('curl_init')) {
    $ch = curl_init($url);
    curl_setopt_array($ch, [
        CURLOPT_RETURNTRANSFER => true,
        CURLOPT_TIMEOUT => TIMEOUT,
        CURLOPT_CONNECTTIMEOUT => 10,
        CURLOPT_FOLLOWLOCATION => false,
        CURLOPT_USERAGENT => 'NavalMotor-DisenoFV/1.0 (+https://navalmotor.com/bluetti)',
    ]);
    $body = curl_exec($ch);
    $code = (int)curl_getinfo($ch, CURLINFO_HTTP_CODE);
    curl_close($ch);
} else {
    $ctx = stream_context_create(['http' => [
        'timeout' => TIMEOUT,
        'ignore_errors' => true,
        'follow_location' => 0,
        'header' => "User-Agent: NavalMotor-DisenoFV/1.0 (+https://navalmotor.com/bluetti)\r\n",
    ]]);
    $body = @file_get_contents($url, false, $ctx);
    if (isset($http_response_header[0]) && preg_match('/\s(\d{3})\s?/', $http_response_header[0], $m)) $code = (int)$m[1];
}

if ($body === false || $code === 0) out(502, ['error' => 'No se pudo conectar con PVGIS. Probá de nuevo en un rato.']);
$json = json_decode((string)$body, true);
if ($code !== 200) {
    $msg = is_array($json) && isset($json['message']) ? (string)$json['message'] : "PVGIS respondió con el error {$code}.";
    out(($code >= 400 && $code < 600) ? $code : 502, ['error' => $msg]);
}
if (!is_array($json)) out(502, ['error' => 'PVGIS devolvió una respuesta que no se puede leer.']);

@file_put_contents($cacheFile, (string)$body, LOCK_EX);
echo $body;

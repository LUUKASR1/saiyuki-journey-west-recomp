<#
  Saiyuki: Journey West - visualizador da fonte de texto (GRP/FONT.GRP)
  Formato: glifos 8x8, 4bpp (nibble baixo = pixel esquerdo), 32 bytes por glifo, em sequencia.
  Uso: saiyuki_font.ps1 -File FONT.GRP [-Base 0x10] [-First 0] [-Count 256]
#>
param([Parameter(Mandatory)] [string]$File, [int]$Base = 0x10, [int]$First = 0, [int]$Count = 256, [int]$PerRow = 16)
$f = [IO.File]::ReadAllBytes($File)
$map = @{ 0 = ' '; 1 = '.'; 2 = ':'; 3 = '#' }
$total = [math]::Floor(($f.Length - $Base) / 32)
$last = [math]::Min($First + $Count, $total)
for ($g0 = $First; $g0 -lt $last; $g0 += $PerRow) {
    $hdr = ''; for ($g = $g0; $g -lt [math]::Min($g0 + $PerRow, $last); $g++) { $hdr += ('{0:X3}' -f $g).PadRight(9) }
    $hdr
    for ($y = 0; $y -lt 8; $y++) {
        $line = ''
        for ($g = $g0; $g -lt [math]::Min($g0 + $PerRow, $last); $g++) {
            for ($x = 0; $x -lt 8; $x++) {
                $byte = $f[$Base + $g * 32 + $y * 4 + [math]::Floor($x / 2)]
                $v = if ($x % 2 -eq 0) { $byte -band 0xF } else { $byte -shr 4 }
                $line += if ($map.ContainsKey([int]$v)) { $map[[int]$v] } else { '?' }
            }
            $line += ' '
        }
        $line
    }
}

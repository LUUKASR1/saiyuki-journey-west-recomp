<#
  Saiyuki: Journey West (USA, SLUS-01381) - ferramenta de texto dos eventos (dump / stats / insert)

  Formato (engenharia reversa):
    *EVENT[F|M].DAT = sequencia de slots de 0x3000 bytes (F = protagonista feminina, M = masculino)
    Slot: u32 N (contagem de linhas de 32 bytes); linhas 1..N-1 = instrucoes (u32 opcode + 7 u32 args)
          linha N = FFFFFFFF (terminador); texto comeca em N*0x20 + 0x20; strings terminadas em 00; resto = zeros
    Instrucoes de texto (opcodes em $TEXTOPS) guardam no campo 4 o offset da string relativo ao inicio do texto.
    Codificacao: ASCII + dicionario DTE 0xB0-0xDF (tabela no SLUS_013.81, ordem inversa a partir de 0xDA78C)
    Marcadores no .txt: {n} = 0x0A (quebra de linha), {XX} = byte cru em hex, '\X' = codigo de controle do jogo

  Uso:
    saiyuki_text.ps1 -Mode dump   -File X.DAT -Out X.txt
    saiyuki_text.ps1 -Mode stats  -File X.DAT
    saiyuki_text.ps1 -Mode insert -File X.DAT -Txt X_ptbr.txt -Out X_novo.DAT
#>
param(
    [ValidateSet('dump', 'stats', 'insert')] [string]$Mode = 'dump',
    [Parameter(Mandatory)] [string]$File,
    [string]$Txt,
    [string]$Out,
    [switch]$Ptbr   # dump: decodifica os codigos dos acentos (use em .DAT ja traduzido)
)
$ErrorActionPreference = 'Stop'
$SLOT = 0x3000
$DTE = @('You','you','I ','ing ',"'s ","'t ",'as','ar','at','an','be','er','ed','es','he','ha',
         'is','it','in','ll','me','no','or','on','ou','re','ri','so','st','us','th','Th',
         'to','Wh','e.','a ','d ','e ','m ','n ','s ','t ','y ',', ','. ','! ','? ','..')
# Opcodes cujo campo 4 e offset de texto (confirmado por -Mode stats)
$TEXTOPS = @(0x28, 0x29, 0x2A)
# Caracteres acentuados -> byte da fonte (glifos gerados por tools/saiyuki_ptbr_font.py; manter os dois iguais).
# Dictionary diferencia maiusculas (o @{} do PowerShell nao). Sem mapeamento, o encoder remove o acento.
$CHARMAP = New-Object 'System.Collections.Generic.Dictionary[string,int]'
@{ 0xE1 = 0x5B; 0xE0 = 0x5D; 0xE2 = 0x5E; 0xE3 = 0x5F; 0xE9 = 0x60; 0xEA = 0x7B; 0xED = 0x7C; 0xF3 = 0x7D
   0xF4 = 0x7E; 0xF5 = 0x40; 0xFA = 0x24; 0xE7 = 0x2A; 0xC9 = 0x3D; 0xC1 = 0x3B; 0xCD = 0x22; 0xD3 = 0x3C
   0xDA = 0x3E; 0xC0 = 0x26 }.GetEnumerator() | ForEach-Object { $CHARMAP[[string][char]$_.Key] = $_.Value }
# Na traducao: nao usar " (vira Í) nem & (vira À); usar ' para aspas.
$REVMAP = @{}; foreach ($k in $CHARMAP.Keys) { $REVMAP[[int]$CHARMAP[$k]] = $k }

function Get-Slots([byte[]]$b) {
    $list = @()
    for ($s = 0; $s + $SLOT -le $b.Length; $s += $SLOT) {
        $n = [BitConverter]::ToUInt32($b, $s)
        if ($n -lt 2 -or $n -ge ($SLOT / 0x20)) { continue }
        $term = $s + [int]$n * 0x20
        if ([BitConverter]::ToUInt32($b, $term) -ne [uint32]4294967295) { continue }
        $txt = $term + 0x20
        $offs = New-Object System.Collections.Generic.List[int]
        $q = $txt
        while ($q -lt $s + $SLOT -and $b[$q] -ne 0) {
            $offs.Add($q - $txt)
            while ($b[$q] -ne 0) { $q++ }
            $q++
        }
        $list += [pscustomobject]@{ Index = [int]($s / $SLOT); Base = $s; N = [int]$n; Text = $txt; End = $q; Offsets = $offs }
    }
    return $list
}

function Decode-Str([byte[]]$b, [int]$p) {
    $sb = New-Object System.Text.StringBuilder
    while ($b[$p] -ne 0) {
        $c = $b[$p]
        if ($c -ge 0xB0 -and $c -le 0xDF) { [void]$sb.Append($DTE[$c - 0xB0]) }
        elseif ($c -eq 0x0A) { [void]$sb.Append('{n}') }
        elseif ($Ptbr -and $REVMAP.ContainsKey([int]$c)) { [void]$sb.Append($REVMAP[[int]$c]) }
        elseif ($c -eq 0x7B -or $c -eq 0x7D) { [void]$sb.Append('{' + ('{0:X2}' -f $c) + '}') }
        elseif ($c -ge 0x20 -and $c -lt 0x7F) { [void]$sb.Append([char]$c) }
        else { [void]$sb.Append('{' + ('{0:X2}' -f $c) + '}') }
        $p++
    }
    return $sb.ToString()
}

function Encode-Str([string]$t) {
    $out = New-Object System.Collections.Generic.List[byte]
    $i = 0
    while ($i -lt $t.Length) {
        if ($t[$i] -eq '{') {
            $j = $t.IndexOf('}', $i)
            $tok = $t.Substring($i + 1, $j - $i - 1)
            if ($tok -eq 'n') { $out.Add(0x0A) } else { $out.Add([Convert]::ToByte($tok, 16)) }
            $i = $j + 1; continue
        }
        # DTE guloso (maior trecho primeiro)
        $best = -1; $bestLen = 0
        for ($k = 0; $k -lt $DTE.Count; $k++) {
            $d = $DTE[$k]
            if ($d.Length -gt $bestLen -and $i + $d.Length -le $t.Length -and [string]::CompareOrdinal($t, $i, $d, 0, $d.Length) -eq 0) { $best = $k; $bestLen = $d.Length }
        }
        if ($best -ge 0 -and $bestLen -ge 2) { $out.Add([byte](0xB0 + $best)); $i += $bestLen; continue }
        $ch = [string]$t[$i]
        if ($CHARMAP.ContainsKey($ch)) { $out.Add([byte]$CHARMAP[$ch]) }
        else {
            $plain = $ch.Normalize([Text.NormalizationForm]::FormD)[0]
            if ([int]$plain -ge 0x20 -and [int]$plain -lt 0x7F) { $out.Add([byte][int]$plain) }
            else { throw "Caractere sem mapeamento: '$ch' (U+{0:X4})" -f [int][char]$ch }
        }
        $i++
    }
    return ,$out.ToArray()
}

$b = [IO.File]::ReadAllBytes($File)
$slots = Get-Slots $b

switch ($Mode) {
'dump' {
    $sb = New-Object System.Text.StringBuilder
    [void]$sb.AppendLine("# $([IO.Path]::GetFileName($File)) - $($slots.Count) eventos. Traduza apenas o texto depois de '> '. Nao mexa nas tags <slot.idx>.")
    foreach ($s in $slots) {
        [void]$sb.AppendLine(("#### SLOT {0:D3}  livre={1} bytes" -f $s.Index, ($s.Base + $SLOT - $s.End)))
        for ($i = 0; $i -lt $s.Offsets.Count; $i++) {
            [void]$sb.AppendLine(("<{0:D3}.{1:D3}> {2}" -f $s.Index, $i, (Decode-Str $b ($s.Text + $s.Offsets[$i]))))
        }
    }
    if ($Out) { [IO.File]::WriteAllText($Out, $sb.ToString(), (New-Object System.Text.UTF8Encoding($false))); "OK $($slots.Count) eventos -> $Out" } else { $sb.ToString() }
}
'stats' {
    $hit = @{}; $tot = @{}
    foreach ($s in $slots) {
        $set = New-Object 'System.Collections.Generic.HashSet[int]'; foreach ($o in $s.Offsets) { [void]$set.Add($o) }
        for ($r = 1; $r -lt $s.N; $r++) {
            $p = $s.Base + $r * 0x20; $op = [BitConverter]::ToUInt32($b, $p); $f4 = [int][BitConverter]::ToUInt32($b, $p + 16)
            if ($f4 -eq 0) { continue }
            $tot[$op]++; if ($set.Contains($f4)) { $hit[$op]++ }
        }
    }
    $tot.Keys | Sort-Object | ForEach-Object { '{0:X2}: {1,5} instr com campo4<>0, = offset de string em {2,5}' -f $_, $tot[$_], [int]$hit[$_] }
    "livre minimo: " + (($slots | ForEach-Object { $_.Base + $SLOT - $_.End } | Measure-Object -Minimum).Minimum) + " bytes"
}
'insert' {
    $tr = @{}
    foreach ($line in [IO.File]::ReadAllLines($Txt, [Text.Encoding]::UTF8)) {
        if ($line -match '^<(\d{3})\.(\d{3})> ?(.*)$') { $tr["$([int]$matches[1]).$([int]$matches[2])"] = $matches[3] }
    }
    $nb = [byte[]]$b.Clone()
    $changed = 0
    foreach ($s in $slots) {
        $blob = New-Object System.Collections.Generic.List[byte]
        $map = @{}
        for ($i = 0; $i -lt $s.Offsets.Count; $i++) {
            $map[$s.Offsets[$i]] = $blob.Count
            $key = "$($s.Index).$i"
            $p = $s.Text + $s.Offsets[$i]; $e = $p; while ($b[$e] -ne 0) { $e++ }
            # linha nao traduzida (ou igual ao original) mantem os bytes originais
            if ($tr.ContainsKey($key) -and $tr[$key] -cne (Decode-Str $b $p)) { $enc = Encode-Str $tr[$key] }
            else { $enc = $b[$p..($e - 1)] }
            $blob.AddRange([byte[]]$enc); $blob.Add(0)
        }
        $room = $s.Base + $SLOT - $s.Text
        if ($blob.Count + 1 -gt $room) { throw ("SLOT {0:D3}: texto excede o espaco ({1} > {2} bytes)" -f $s.Index, ($blob.Count + 1), $room) }
        for ($r = 1; $r -lt $s.N; $r++) {
            $p = $s.Base + $r * 0x20; $op = [BitConverter]::ToUInt32($b, $p)
            if ($TEXTOPS -contains $op) {
                $f4 = [int][BitConverter]::ToUInt32($b, $p + 16)
                if (-not $map.ContainsKey($f4)) { throw ("SLOT {0:D3} instr {1}: offset 0x{2:X} nao aponta para inicio de string" -f $s.Index, $r, $f4) }
                [Array]::Copy([BitConverter]::GetBytes([uint32]$map[$f4]), 0, $nb, $p + 16, 4)
            }
        }
        [Array]::Clear($nb, $s.Text, $room)
        $blob.CopyTo($nb, $s.Text)
        $changed++
    }
    [IO.File]::WriteAllBytes($Out, $nb)
    "OK: $changed eventos reconstruidos, $($tr.Count) linhas traduzidas -> $Out"
}
}

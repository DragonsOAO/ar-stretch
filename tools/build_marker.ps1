Add-Type -AssemblyName System.Drawing
$assetDir = Join-Path $PSScriptRoot '../assets'
$image = [System.Drawing.Bitmap]::new((Join-Path $assetDir 'ar-stretch-card.png'))
# Generated card: black square bounds 73..1181, inner artwork 158..1095.
$inner = $image.Clone([System.Drawing.Rectangle]::new(158,158,938,938),$image.PixelFormat)
$sample = [System.Drawing.Bitmap]::new(16,16)
$graphics = [System.Drawing.Graphics]::FromImage($sample)
$graphics.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
$graphics.DrawImage($inner,0,0,16,16)
$lines = [System.Collections.Generic.List[string]]::new()
for($rotation=0;$rotation -lt 4;$rotation++) {
  foreach($channel in @('B','G','R')) {
    for($y=0;$y -lt 16;$y++) {
      $row=for($x=0;$x -lt 16;$x++) { '{0,3}' -f $sample.GetPixel($x,$y).$channel }
      $lines.Add(($row -join ' '))
    }
  }
  $lines.Add('')
  $sample.RotateFlip([System.Drawing.RotateFlipType]::Rotate270FlipNone)
}
[System.IO.File]::WriteAllLines((Join-Path $assetDir 'ar-stretch.patt'),$lines)
$graphics.Dispose();$sample.Dispose();$inner.Dispose();$image.Dispose()

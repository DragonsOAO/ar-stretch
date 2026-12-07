Add-Type -AssemblyName System.Drawing
$iconDir = Join-Path $PSScriptRoot '..\assets'
$bitmap = [System.Drawing.Bitmap]::new(512,512)
$graphics = [System.Drawing.Graphics]::FromImage($bitmap)
$graphics.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
$graphics.Clear([System.Drawing.ColorTranslator]::FromHtml('#09262d'))
$gold = [System.Drawing.SolidBrush]::new([System.Drawing.ColorTranslator]::FromHtml('#f4b942'))
$pale = [System.Drawing.SolidBrush]::new([System.Drawing.ColorTranslator]::FromHtml('#e7f4ef'))
$pen = [System.Drawing.Pen]::new($gold,28)
$pen.StartCap = [System.Drawing.Drawing2D.LineCap]::Round
$pen.EndCap = [System.Drawing.Drawing2D.LineCap]::Round
$graphics.FillEllipse($pale,224,126,64,64)
$graphics.DrawBezier($pen,143,190,183,236,222,246,256,245)
$graphics.DrawBezier($pen,256,245,290,246,329,236,369,190)
$graphics.DrawLine($pen,256,222,256,301)
$graphics.DrawLine($pen,256,301,209,367)
$graphics.DrawLine($pen,256,301,303,367)
$ring = [System.Drawing.Pen]::new([System.Drawing.ColorTranslator]::FromHtml('#2c5962'),5)
$graphics.DrawArc($ring,110,110,292,292,45,90)
foreach($item in @(@('icon-192.png',192),@('icon-512.png',512),@('icon-maskable-512.png',512),@('apple-touch-icon.png',180))) {
  $size=[int]$item[1]
  $resized=[System.Drawing.Bitmap]::new($size,$size)
  $ctx=[System.Drawing.Graphics]::FromImage($resized)
  $ctx.InterpolationMode=[System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
  $ctx.DrawImage($bitmap,0,0,$size,$size)
  $resized.Save((Join-Path $iconDir $item[0]),[System.Drawing.Imaging.ImageFormat]::Png)
  $ctx.Dispose(); $resized.Dispose()
}
$ring.Dispose();$pen.Dispose();$gold.Dispose();$pale.Dispose();$graphics.Dispose();$bitmap.Dispose()

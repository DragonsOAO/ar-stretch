$ErrorActionPreference='Stop'
$project=Split-Path $PSScriptRoot -Parent
$sdk=Join-Path $env:LOCALAPPDATA 'Android/Sdk'
$jdk='C:/Program Files/Android/Android Studio/jbr'
$env:JAVA_HOME=$jdk
$env:PATH="$jdk/bin;$env:PATH"
$buildTools=Join-Path $sdk 'build-tools/35.0.0'
$sdkAndroidJar=Join-Path $sdk 'platforms/android-35/android.jar'
$build=Join-Path $project 'tmp/android-build'
$output=Join-Path $project 'output/android'
foreach($dir in @($build,$output,"$build/assets/web/assets","$build/res/drawable","$build/classes","$build/dex")) {
    New-Item -ItemType Directory -Path $dir -Force | Out-Null
}
function Run-Tool($tool,$arguments) {
    & $tool @arguments
    if($LASTEXITCODE -ne 0) { throw "$tool failed ($LASTEXITCODE)" }
}
Copy-Item -LiteralPath $sdkAndroidJar -Destination "$build/android.jar" -Force
$androidJar="$build/android.jar"
foreach($name in @('app.js','styles.css')) { Copy-Item -LiteralPath (Join-Path $project $name) -Destination "$build/assets/web/$name" -Force }
$html=[IO.File]::ReadAllText((Join-Path $project 'index.html')).Replace('  <script defer src="pwa.js"></script>','')
[IO.File]::WriteAllText("$build/assets/web/index.html",$html,[Text.UTF8Encoding]::new($false))
foreach($name in @('aframe-1.5.0.min.js','arjs-3.4.5.js','stretch-coach.glb','camera_para.dat','ar-stretch.patt','ar-stretch-card.png','icon-192.png','apple-touch-icon.png','AFRAME-LICENSE.txt','ARJS-LICENSE.txt')) {
    Copy-Item -LiteralPath (Join-Path $project "assets/$name") -Destination "$build/assets/web/assets/$name" -Force
}
Copy-Item -LiteralPath (Join-Path $project 'assets/icon-192.png') -Destination "$build/res/drawable/app_icon.png" -Force
Copy-Item -LiteralPath "$project/android/AndroidManifest.xml" -Destination "$build/AndroidManifest.xml" -Force
Push-Location $build
try {
    Run-Tool "$buildTools/aapt2.exe" @('compile','--dir','res','-o','resources.zip')
    Run-Tool "$buildTools/aapt2.exe" @('link','-o','unsigned.apk','-I',$androidJar,'--manifest','AndroidManifest.xml','--auto-add-overlay','resources.zip')
} finally { Pop-Location }
Run-Tool "$jdk/bin/javac.exe" @('-encoding','UTF-8','-source','8','-target','8','-classpath',$androidJar,'-d',"$build/classes", "$project/android/src/com/dragonsoao/arstretch/MainActivity.java")
$classes=@(Get-ChildItem "$build/classes" -Filter '*.class' -Recurse | ForEach-Object FullName)
Run-Tool "$buildTools/d8.bat" (@('--lib',$androidJar,'--min-api','26','--output',"$build/dex")+$classes)
Run-Tool "$jdk/bin/jar.exe" @('uf',"$build/unsigned.apk",'-C',"$build/dex",'classes.dex','-C',$build,'assets')
Run-Tool "$buildTools/zipalign.exe" @('-f','4',"$build/unsigned.apk","$build/aligned.apk")
$key="$output/ar-stretch-local.keystore"
if(!(Test-Path -LiteralPath $key)) {
    Run-Tool "$jdk/bin/keytool.exe" @('-genkeypair','-keystore',$key,'-storepass','android','-keypass','android','-alias','ar-stretch','-keyalg','RSA','-keysize','2048','-validity','10000','-dname','CN=AR Stretch Local Build')
}
$apk="$output/AR-Stretch-1.0.apk"
Run-Tool "$buildTools/apksigner.bat" @('sign','--ks',$key,'--ks-key-alias','ar-stretch','--ks-pass','pass:android','--key-pass','pass:android','--out',$apk,"$build/aligned.apk")
Run-Tool "$buildTools/apksigner.bat" @('verify','--verbose',$apk)
Push-Location $output
try { Run-Tool "$buildTools/aapt.exe" @('dump','badging','AR-Stretch-1.0.apk') } finally { Pop-Location }
Get-Item -LiteralPath $apk | Select-Object FullName,Length

function build_reference {
    $ErrorActionPreference='Stop'
    [Console]::OutputEncoding=[System.Text.UTF8Encoding]::new($false)
    $env:PYTHONIOENCODING='utf-8'
    $env:PATH='C:\msys64\ucrt64\bin;'+$env:PATH
    $projectRoot=Split-Path $PSScriptRoot -Parent
    $resolver=Join-Path $projectRoot 'DemoTest\resolve_reference.py'
    $archive=& python $resolver 'C++基准参考源码.zip'
    if($LASTEXITCODE -ne 0){throw 'Pinned reference preparation failed'}
    $archive=($archive | Select-Object -Last 1).Trim()
    $work=Join-Path ([IO.Path]::GetTempPath()) ('starlink_cpp_reference_'+[guid]::NewGuid().ToString('N'))
    New-Item -ItemType Directory -Path $work | Out-Null
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    [IO.Compression.ZipFile]::ExtractToDirectory($archive, $work)
    $src=Join-Path $work 'upstream'
    $units=@()
    foreach($unit in @('satmisc/satdetect_live.cpp','satmisc/satdetect_systems.cpp','satmisc/line_tracker.cpp','satmisc/sat_id.cpp','geo/passes.cpp','geo/doppler_fit.cpp','dsp/dsp_compat.cpp')) {
        $units += Join-Path "$src/core/src" $unit
    }
    Push-Location $work
    try {
     & g++.exe -std=c++17 -O2 -flto -D_USE_MATH_DEFINES -DDECT2_PORTABLE -ffunction-sections -fdata-sections '-Wl,--gc-sections' "-I$src/core/include" ./main.cpp @units -o ./starlink_test.exe
     if($LASTEXITCODE -ne 0){throw 'Build failed; existing executable preserved'}
     Copy-Item -LiteralPath "$work\starlink_test.exe" -Destination (Join-Path $projectRoot 'DemoTest\cpp-reference\starlink_test.exe') -Force
    } finally {Pop-Location}
    Write-Output 'Archived reference build succeeded; existing project sources unchanged.'
}

build_reference

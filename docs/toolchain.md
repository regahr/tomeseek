# Getting the Blood compiler

tomeseek is built with Blood 0.0.23. The version is pinned in `workspace.blood`
(`toolchain: "0.0.23"`) and in `package.lock`.

## Requirements

- A Mac with Apple silicon (arm64) running macOS 15 or later.
- Clang 16 or later.

## 1. Download the release

Releases are at https://github.com/anomalyco/blood/releases/download/v0.0.23/

Download these two files from that folder:

- `blood-0.0.23-macos-arm64.tar.gz`
- `SHA256SUMS.txt`

## 2. Check the download

Run this in the folder where you saved the two files:

```
grep macos-arm64 SHA256SUMS.txt | shasum -a 256 -c -
```

The expected SHA-256 of `blood-0.0.23-macos-arm64.tar.gz` is:

```
f211878a859e2c230a952092a10b07979783afc18d68ab321f4ea927c3e34355
```

Do not use the archive if the check fails.

## 3. Unpack

Unpack the archive into any folder:

```
tar -xzf blood-0.0.23-macos-arm64.tar.gz -C <folder>
```

Keep the `blood` binary and the `std-store` folder together in the same
folder. The compiler needs both.

## 4. Build tomeseek

Set this so that no other version of Blood is downloaded:

```
export BLOOD_TOOLCHAIN=local
```

Then, from the repository root, with `blood` on your path:

```
blood pkg fetch
blood test
blood build tomeseek.main -o tomeseek
```

## Optional: making the catalogue pack

Python 3 with the `duckdb` package is needed only to make the catalogue pack
with `pack/recipe.py`. You do not need it to build or test tomeseek.

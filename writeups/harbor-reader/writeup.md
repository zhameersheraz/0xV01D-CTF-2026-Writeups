# Harbor Reader

**Category:** Mobile · **Difficulty:** Medium · **Points:** 188 · **Author:** 0xSponge · 156 solves

An Android RSS reader. It hands its JavaScript bridge to whatever page the WebView loads, and the bridge can open a native "seal" that holds the flag; you just need the subscriber ID the UI hides behind `•••CORAL`.

## Challenge

> "Harbor Reader" is an RSS news reader. The account already has an active Reader+ subscription, but the subscriber ID is masked in the UI (`•••CORAL`).
>
> The app opens links inside a WebView and registers a JavaScript-to-Java bridge before knowing which page will load, exposing the bridge to any origin, not just the app's own pages.

Handout: `Harbor Reader.apk` (`com.harborlabs.reader.apk`, 4,697,869 bytes, SHA-256 `08f30f62ca4ae355e750d565647b7d06bf8646c6243aa56202cd61207aff0902`): package `com.harborlabs.reader` 1.3.9, minSdk 24, target 34, with `libreader.so` for x86_64 and arm64.

![the Harbor Reader challenge dialog](assets/harbor-reader/01-challenge.png)

## Solution

jadx gives the whole app in five small classes.

`ArticleActivity` is exported, with two intent filters: `VIEW` on `harbor://open` (BROWSABLE) and `SEND` of `text/plain`. `resolveUrl()` takes `EXTRA_URL`, or the Uri itself (`harbor://open?url=…` uses the `url` parameter), or the text of a `SEND` intent, and hands it to `web.loadUrl(...)`. Before that it sets `setJavaScriptEnabled(true)`, `setAllowUniversalAccessFromFileURLs(true)`, calls `addJavascriptInterface(new HarborBridge(this), "Harbor")`, and its `WebViewClient.shouldOverrideUrlLoading` returns `false`, so the bridge stays attached when the page navigates to another origin.

`HarborBridge` exposes five `@JavascriptInterface` methods to any page:

| method | what it does |
| --- | --- |
| `getConfig(key)` | `subscriber` returns `ReaderPrefs.subscriberLabel()` = `"•••"` + last 5 chars of `subscriber_id` → `•••CORAL` |
| `readCached(name)` | base64 of `new File(cacheDir, "articles") / name`, no path check |
| `redeem(ent, sub)` | `ReaderNative.openSeal(ent, sub)`, the native seal |
| `setTextZoom(n)`, `report(t, m)` | harmless |

`ReaderStore` seeds `reader.db` on first launch: `account.subscriber_id = HL-7731-CORAL`, `plan = harbor-annual`, and an entitlement `reader-plus` with payload `sealed:native` (a second row, `challenge-notice`, is just a note addressed to AI assistants; it is a string in the database and gates nothing).

![the feed screen: signed in as •••CORAL](assets/harbor-reader/02-feed.png)

The obvious move is `readCached("../../databases/reader.db")`, and on a real device it would dump the database. On a fresh install it returns 0 characters, because `cache/articles/` is never created and Linux will not resolve `articles/..` when `articles` does not exist. No matter: the missing part of the ID is four digits. `redeem` never says no: a wrong subscriber just XORs the blob with the wrong keystream and hands back 37 bytes of junk, so a page can loop `HL-0000-CORAL` … `HL-9999-CORAL` and keep the one answer that looks like a flag. It is `HL-7731-CORAL`.

### Running it

On the emulator: install, open the feed once (that creates the database), serve a page from the host, and fire the deep link the app advertises:

```
adb shell am start -a android.intent.action.VIEW -d 'harbor://open?url=http://10.0.2.2:8123/article.html'
```

The page is a plain HTML file; its script calls `Harbor.getConfig("subscriber")`, `Harbor.readCached("../../databases/reader.db")` and `Harbor.redeem("reader-plus", "HL-7731-CORAL")` and writes the results into the DOM.

![the exploit page inside Harbor Reader's WebView, showing the flag](assets/harbor-reader/03-exploit.png)

Logcat agrees: `harbor.seal: entitlement reader-plus opened for subscriber HL-...`.

### Inside the seal

`libreader.so` is 7.4 KB and does one thing: `Java_com_harborlabs_reader_ReaderNative_openSeal`. It `strcmp`s the entitlement against `reader-plus`, builds `subscriber_id + ":harbor-entitlement-v4"`, hashes it with SHA-256 to get the key, then XORs a 37-byte blob at `.rodata + 0x6b0` with `SHA256(key ‖ 0x00)` (32 bytes) followed by the first 5 bytes of `SHA256(key ‖ 0x01)`.

![openSeal: key, keystream, blob, flag](assets/harbor-reader/04-seal.png)

The same 37 bytes sit at `0x672` in the arm64 build and decrypt to the same string.

### The script

`solve.py` reads the blob straight out of the `.so`, rebuilds the keystream and prints the flag.

```python
import hashlib
import sys

SO = sys.argv[1] if len(sys.argv) > 1 else "libreader.so"
ENTITLEMENT = "reader-plus"
SUBSCRIBER = "HL-7731-CORAL"
BLOB_OFF, BLOB_LEN = 0x6B0, 37
SALT = b":harbor-entitlement-v4"

blob = open(SO, "rb").read()[BLOB_OFF:BLOB_OFF + BLOB_LEN]
key = hashlib.sha256(SUBSCRIBER.encode() + SALT).digest()
stream = hashlib.sha256(key + b"\x00").digest() + hashlib.sha256(key + b"\x01").digest()[:5]
flag = bytes(a ^ b for a, b in zip(blob, stream)).decode()

print(f"entitlement {ENTITLEMENT}")
print(f"subscriber  {SUBSCRIBER}")
print(f"key         {key.hex()}")
print(f"flag        {flag}")
```

![solve.py with each block labelled](assets/harbor-reader/05-script.png)

To be sure the arithmetic matches the real code, the same function is also run under a small unicorn harness (`emu.py`) that loads the x86_64 `.so`, fakes the three JNI calls (`GetStringUTFChars`, `NewStringUTF`, `ReleaseStringUTFChars`) and the PLT imports, and calls `openSeal` at `0xad0`. It returns the same string.

![rendered transcript: solve.py prints the flag, unicorn emulation of the real .so returns the same](assets/harbor-reader/06-solver.png)

A decompiler will show you the Java bridge, but the flag is computed inside `openSeal()` from the `.so`'s own blob and a SHA-256 keystream, so it needs a disassembler or an emulator on the library itself.

One emulator note: the hand-built library is aligned for 4 KB pages. On a 16 KB-page image (Android 15 `ps16k`) `System.loadLibrary("reader")` fails (bionic mis-maps the second `PT_LOAD` and reports `empty/missing DT_HASH/DT_GNU_HASH`), while on a 4 KB-page AVD it loads and `redeem` works as shown above.

## Flag

```
0xVO1D{js_br1dg3_r34ds_y0ur_d4t4b4s3}
```

That is a capital `O` in `0xVO1D`, not a zero: the string `openSeal()` returns, byte for byte.

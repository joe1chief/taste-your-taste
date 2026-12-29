---
name: quran-android
description: Read and search the Quran in the Quran for Android app, in Arabic or English. Use when the task involves opening a verse by surah and number, copying its Arabic text, reading its tafseer or translation, finding which verses contain a word, checking a page or juz number, or bookmarking a verse.
keywords: [quran, قرآن, القرآن, مصحف, surah, سورة, ayah, آية, verse, juz, tafseer, تفسير, translation, bookmark, arabic]
platform: android
app_package: com.quran.labs.androidquran
author: ahmed-shorbagy
---

# Quran for Android

Open it with `phone_open({app: "com.quran.labs.androidquran"})`. No sign in is needed.

Quote verses and tafseer only as the app shows them, never from memory. If you could not read something in the app, say so. Add or remove a bookmark only when the task asks for it.

## First use
- "Download Required Files?" can be answered NO. Pages still load online.
- Android's "Viewing full screen" notice covers the first page. While it is up, a tap by text or id is refused with "The phone is locked", although it is not locked. Take a screenshot and tap `Got it` by its x and y, as one direct tap and not inside a script. Ask the person only if that also fails.
- The first tap on a page can ask to download one or two small files. Tapping a verse needs them, so answer YES if the person allows downloads.

## Go to a verse
1. On the home screen or in a page, open More options, then Go to page (انتقال سريع).
2. Fill `sura_spinner` with the surah number, such as 18, then fill `ayah_spinner`. In an English app an Arabic surah name silently becomes surah 1.
3. Read both fields before you tap OK. A verse number that is too high becomes the last verse. Then the verse does not exist, so say that and do not read the last one instead. To cancel, press Back until the dialog is gone. The first presses only close the keyboard and the suggestions.
4. The page opens with the verse highlighted. Now a tap on a verse opens its toolbar, and other taps can do nothing. Press Back once to get normal taps again. That Back does not leave the page.

## Read a page
- The normal page is a picture. No verse text is in the UI tree, and a verse copied from a screenshot can be wrong, so use the text view.
- One tap shows the bars: the surah name, "Page 294, Juz' 15", `goto_translation` and More options. The next tap hides them, so look for `Navigate up` before you tap.
- Swipe from left to right for the next page.

## Copy a verse and its tafseer
1. On any page, show the bars and tap `goto_translation`. The button becomes `goto_quran`.
2. If a list opens instead, no tafseer is downloaded. Tapping a row downloads it at once, so ask which one if the task does not say. Go back to the page, show the bars and tap `goto_translation` again.
3. Only now use Go to page, even if you are already on the right page. The text view scrolls to the verse and highlights it. If it is not on the screen, scroll down once.
4. Take a screenshot. The highlighted verse has its number, such as 18:10 (١٨:١٠ in an Arabic app), which is missing from the tree. Copy that verse and the tafseer under it from the `text` elements. The first `text` is often the end of the verse before it.
5. If there is tafseer but no Arabic verse, open Search, search any Arabic word and tap `GET ARABIC SEARCH DATABASE`. That adds the verses here too.
6. A long tafseer is cut and ends in "المزيد…". Tap that word by its position to open the rest.

## Search
- Use Search on the home screen or under More options. Fill `search_src_text` and press Enter.
- Type Arabic without vowel marks. "كُرْسِيُّهُ" finds nothing, "كرسيه" finds 2 verses.
- "No results found" means nothing while `GET ARABIC SEARCH DATABASE` is on the screen. Tap it and wait. The results load by themselves.
- It searches inside verses only. It does not know surah names or numbers like 2:255, so use Go to page for those.
- `verseLocation` has the surah, verse and page. `verseText` has no vowel marks, so copy the verse from the text view.

## Bookmark a verse
1. Use Go to page from the home screen, so that the verse opens on the page picture and not in the text view.
2. Take a screenshot and tap the highlighted words. The toolbar opens above them. Its icons have no labels. The first one is `cab_bookmark_ayah`.
3. Take another screenshot. A filled bookmark icon means that the verse is already saved, and tapping it removes the bookmark with no question. Tap it only if that is what the task wants.
4. The toolbar closes with no message. Confirm on the home screen under BOOKMARKS (المرجعيات), in Ayah Bookmarks. Recent pages, in the same tab, is only history.
- To remove one, tap its row in Ayah Bookmarks, then tap the highlighted verse and the same icon.
- `favorite_item` in the top bar is for the whole page, not the verse.
- Earlier pages and searches stay behind the current one, so the home screen can be several Back presses away. Look for the BOOKMARKS tab after each press.

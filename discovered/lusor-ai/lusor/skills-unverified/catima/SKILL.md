---
name: catima
description: Use Catima on Android to correct the displayed ID of an existing loyalty card while keeping its QR code value unchanged.
keywords: [catima, loyalty card, card id, barcode value, qr code]
platform: android
app_package: me.hackerchick.catima
---

# Correct a card ID and preserve the QR value

Open the existing card by name and check its ID. If the target is ambiguous, ask which card to edit. Never use Add for a correction.

1. Tap Edit. Check Card ID, Barcode value and Barcode type. For QR Code, keep the original scan value as text, including leading zeros.
2. If Barcode value shows an explicit value, leave it alone. If it shows Same as ID, the QR follows the ID without warning. Before changing Card ID, open the Barcode value dropdown, choose Set barcode value, enter the original ID and confirm with OK. Verify the value now appears in place of Same as ID.
3. If the menu is visible but missing from the screen tree, ask the user to set the original barcode value and confirm. Read the editor again before continuing. Stop if the value is still linked or differs from the original.
4. Replace only Card ID. Check the new ID and original barcode value separately. Keep the QR type and encoding unchanged. Tap Save once. At Update barcode value? choose No to keep the original value.
5. On the saved card, check the displayed ID. Decode the QR locally if possible and compare it with the original. An unreadable editor preview is inconclusive. If decoding is unavailable, check Barcode value in Edit and report that the QR itself remains unverified.

If a save is interrupted or the requested ID is already present, reopen the card and verify both values before writing again. If the original scan value is unknown or the saved QR differs, stop and ask for confirmation.

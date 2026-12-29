---
name: fossify-calculator
description: Use Fossify Calculator on Android to enter arithmetic, verify the result, or read a previous calculation from history.
keywords: [fossify, calculator, arithmetic, calculation history]
platform: android
app_package: org.fossify.math
---

# Fossify Calculator

Open `app://org.fossify.math`. The main screen has a keypad and two display fields. Use `formula` for the expression and `result` for the numeric answer. Read the current screen to find the keypad and use fresh refs after it changes.

## Calculate

1. If the expression is empty and the result is 0, start entering digits. Otherwise hold `btn_clear` to reset the expression on a device that supports long presses. On a device without that gesture, short taps delete one character each. Check the display before entering the new expression.
2. Enter the numbers using `btn_0` through `btn_9`. The four arithmetic operators have IDs `btn_plus`, `btn_minus`, `btn_multiply` and `btn_divide`. Use `btn_decimal` for the decimal separator shown on the current keypad.
3. Tap `btn_equals`. Read `formula` to check the operands and operation, then read `result`. Report the result only after checking both fields. For example, enter 12, multiply by 7, and check for 84.
4. A long press on `result` copies the answer. A long press on `formula` copies the expression. Only copy when the task requests it.

## Read calculation history

Open History from the toolbar or its overflow menu. If the app reports that history is empty, stop there. Read the expression and result from the same row. To read without changing the current calculation, close the dialog with OK or Back; tapping a history row loads it into the calculator. The Clear button in History deletes stored calculations. Use it only when the user requests deletion.

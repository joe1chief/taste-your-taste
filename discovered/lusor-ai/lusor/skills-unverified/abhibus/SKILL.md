---
name: abhibus
description: Search and compare intercity buses in the AbhiBus Android app, and read operators, bus types, departure and arrival times, duration, fares, ratings, seats left and seat layouts for a route and date. Use for questions like which buses run between two Indian cities on a date, which is cheapest or best rated, or whether lower or upper deck sleeper seats are free, without booking.
keywords: [abhibus, bus, buses, bus ticket, intercity, sleeper, seater, volvo, ac bus, ksrtc, tgsrtc, apsrtc, india, route, fare, seats]
platform: android
app_package: com.app.abhibus
author: raj921
---

# AbhiBus: find and compare buses

Tested on an Android 15 emulator (Pixel 6, arm64, Google Play), AbhiBus 4.3.261222 (versionCode 353), signed out.

## Opening and dismissing launch prompts
- Open it with `phone_open({app: "com.app.abhibus"})`.
- First launch opens a `Login in to AbhiBus` bottom sheet with no visible skip or close button. Press Back once to dismiss it; search works without signing in.
- Next comes `Allow Location & discover the ultimate travel experience!`. Tap `Later` (or the `Close sheet` scrim above it).
- Next comes the system prompt `Allow AbhiBus to send you notifications?`. Tap `Don’t allow`.
- On Home, top service tabs are `Buses`, `Flights`, `Trains` and `Hotels`; make sure `Buses` is selected. Bottom bar tabs are `Home`, `Abhicash`, `Bookings`, `Help` and `Account`. Select tabs by label, not position.

## Searching a route
1. Tap `Leaving From` to open the city picker. It has `Search Source` (`Search by Boarding Point`) and `Search Destination` (`Search by Drop Point`). `Clear button` clears the source field.
2. Pick or search the origin city. After choosing it, the screen auto-advances to Destination and shows a `POPULAR DESTINATIONS from <CITY>` chip row above `POPULAR CITIES`, so the same city can appear twice.
3. On a floating Gboard setup, the stylus pill can cover the leftmost city tile in the grid. Type in the search box instead of guessing a hidden tile.
4. Back on Home, tap the travel date on the 5-day strip (month/year on the left, `Today` above the current day). After you tap a date, it shifts into the leftmost day slot and `selected` stays `false` in the accessibility tree, so confirm the date in a screenshot or by reading the leftmost day tile.
5. Tap `Search Buses`.
- On the results screen, read the header (`<From> → <To>` and `<Day DD Mon YYYY>`) before reading any bus. Note that the seat-selection screen can change spelling (for example `Hyderabad → Bengaluru` appears as `Hyderabad → Bangalore`).

## Sort and filter
- On first load of results, a `Tap for Women Zone` tooltip can briefly cover the accessibility tree and leave almost no other nodes. Wait a moment and read the screen again.
- Quick sort and filter controls sit in the dark **bottom bar**, not at the top: `AC`, `Sleeper`, `Toilet`, `Cheapest First` and `Sort & Filters`.
- Active chips appear above the `Boarding Points`, `Dropping Points` and `Operators` tabs with `Reset` and `Remove <label>` buttons. Tapping `Cheapest First` shows `Price Low to High` in the active chip row.
- The `Sleeper` filter also returns combo buses such as `TATA AC Seater/Sleeper`.
- `Sort & Filters` opens `Filter Buses` with `Sort by`, `Bus Type`, `Bus Operator`, `Boarding Points`, `Dropping Points`, `Price`, `Departure Time`, `Single Window`, `Amenities` and `Special Features`, plus `Clear All` and `Show <N> Buses` at the bottom.
- Rating sort inside `Sort by` is labeled `Popularity` / `Rating` (it shows `Popularity Rating` in the active chip row).
- `Sort by` and `Personalised Experiences` (`Preferred Volvo Buses`, `Preferred Top Rated Buses`) are mutually exclusive: the sheet notes `Choose either Sort or Personalised Experiences`.
- In the bottom bar, check the sibling `Selected` node (or the orange checkmark in a screenshot) and the count badge on `Sort & Filters` to confirm active filters.

## Reading bus cards
- Government RTC operators such as `KSRTC Karnataka` and `TGSRTC` stay pinned at the top as collapsed summary cards (for example `19 buses, 609 seats available`, `Starts @ ₹982`) even when sorted or filtered. Expand them with their `expand` chevron when checking all buses or the absolute cheapest fare.
- Sponsored cards labeled `AD` can appear before the regular list. Offer banners and flash-sale ribbons sit between cards; skip promo text when reporting buses.
- Card resource IDs map to `operator_name`, `bus_type`, `departure_time`, `arrival_time` and `fare`. The `strikeout_fare` resource ID is attached to the savings text (for example `Save ₹179`), not the crossed-out original price beside it.
- Treat `fare` as a starting fare and say "from" when reporting it.
- Next-day arrivals have **no** `+1` indicator next to `arrival_time`. Compare `departure_time` and duration (for example `20:09` with `11h.46m` arriving `07:55`) before reporting the arrival day.
- Rating and review count sit as separate sibling text nodes beside `Star` and `Users` icons.
- Scroll down before claiming the total count or lowest fare.

## Seat layout
- Tap the body of the bus card (`serp_service_row`) to open `SeatSelectionActivity`. Tapping `serp_seat_count_*` (`18 Seats`, `28 Seats`) can scroll the list or miss the click while banners/headers settle.
- Both `Lower` (`seat_deck_lower`) and `Upper` (`seat_deck_upper`) decks appear side by side with no deck tabs.
- Fare filter chips sit at the top (`All fares`, `₹2,099, 2 seats left`, etc.). Scroll the seat grid down to reach rear berths and the `Seat Legends` row (`Available`, `For Female`, `For Male`, `Female booked`, `Booked`).
- Read each seat's `content-desc`, not just its `resource-id` or visual box:
  - Free: `Seat L3, ₹2,299, available`
  - Booked: `Seat L6, booked` (still marked `clickable=true` in the tree; both `Booked` and `Female booked` say `booked`)
  - Female only: `Seat U8, ₹2,199, for female` (its `resource-id` still begins with `seat_available_`, and the card shows only a pink bar without text on screen)
- Take a screenshot when confirming female-only or female-booked berths, and report exact seat labels and fares. Opening the seat layout does not book anything.

## Stop and ask first
- Do not tap any seat, pick boarding or dropping points, enter passenger details, apply promo codes or pay unless the person asked for that.
- If the app prompts for login, a phone number, an OTP or a payment screen, hand it to the person.
- Do not cancel, modify or reschedule a trip under `Bookings` unless asked.

## Before reporting
Give the route, date, active sort and filters, and for each bus: operator, bus type, departure and arrival time (noting next day), duration, starting fare ("from"), rating with review count and seats left. Mention collapsed RTC summary cards when relevant, and say if the seat grid or results list was not scrolled to the end.

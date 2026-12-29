---
name: traveloka
description: Navigate the Traveloka Android app to search flights and hotels in Southeast Asia. Use when the task involves comparing flight or hotel options, checking prices, or preparing a booking for user review.
keywords: [traveloka, flights, hotels, travel, indonesia, southeast-asia, tiket-pesawat, hotel]
platform: android
app_package: com.traveloka.android
author: Yuda-witanto
---

# Traveloka

Traveloka is a Southeast Asian travel app for flights, hotels, trains, buses,
attractions, and other travel products. Labels may appear in Bahasa Indonesia
or English depending on the account and device language. Match controls by
their visible label, not by position, because promotions and home shortcuts
change often.

## Before you start

- Traveloka may open on a Login/Daftar screen with Google, TikTok, Facebook,
  and Email atau no. handphone options. If sign in is required, stop and ask
  the user to sign in. Never enter, request, or store a password, one time
  code, payment detail, or passenger identity document.
- Dismiss promotion, notification, and location prompts only with a clear
  close, Nanti, Tolak, or equivalent control. Do not grant location access
  unless the user asked for a nearby search.
- Ask the user before booking, paying, claiming a coupon, saving a property,
  changing account data, or submitting passenger or guest details.
- Prices change quickly. Report the route or property, dates, travellers or
  guests, currency, and whether taxes and fees are included when the screen
  states it. Do not present a search price as a final payable total unless the
  screen says so.

## Search flights

1. From the home screen, open the flight entry, labelled Pesawat or Tiket
   Pesawat.
2. Choose Pergi / Pulang for round trip or one way travel, or Multi-kota for
   a multi city trip when the user asked for it.
3. Set the origin and destination fields. Confirm both city names and airport
   codes, for example Jakarta (CGK) and Singapura (SIN), before searching.
   The swap control between the fields reverses origin and destination.
4. Set the departure date and, when needed, the return date. Removing the
   return date changes the search to one way, so confirm the trip type after
   changing dates.
5. Set passengers and cabin class, shown for example as Ekonomi. Confirm the
   adult, child, and infant counts separately.
6. Tap Cari to open results. The results header repeats the route, and the
   first step may be labelled Pilih penerbangan pergi.
7. Read each flight card carefully: departure and arrival times, airport
   codes, duration, airline, baggage allowance when shown, badges such as
   Direkomendasikan, and the displayed price.
8. Use Termurah for lowest price sorting when available. Use Langsung for
   direct flights and the baggage filter only when the user asked for those
   constraints.
9. Stop before selecting a flight for purchase unless the user confirms the
   exact airline, times, dates, passengers, and price. Never enter passenger
   details or payment details without that confirmation.

## Search hotels

1. From the home screen, open Hotel. The hotel form may be titled Cari tempat
   menginapmu di sini.
2. Tap the destination field. It may initially say Di sekitar saya. In the
   destination picker, the search field says Mau pergi ke mana? and popular
   destinations appear under Destinasi Populer with a Wilayah or Kota badge
   and a property count.
3. Choose the exact destination the user requested. Do not tap Dekat saya or
   Di sekitar saya unless the user asked for nearby properties and approved
   location use.
4. Confirm the stay dates and nights, then confirm rooms, adults, and
   children, shown for example as 1 kamar, 2 dewasa, 0 anak.
5. Tap Cari. The results header repeats the destination, property count,
   dates, rooms, and guests.
6. Use Filter for property constraints, Area for location areas, and Urutkan
   for sorting. Sort options include Popularitas tertinggi, Harga terendah,
   Harga tertinggi, and Rating tertinggi.
7. Read each property card carefully: property name, area, star class when
   shown, review score such as 8,6/10, review count, displayed price, total
   including pajak and biaya when shown, remaining room warnings, and badges
   such as Preferred Partner Plus or Best Price Guarantee.
8. Do not tap Klaim on coupon cards, Aktivasi on payment promotions, or the
   save bookmark unless the user asked for that action.
9. Stop before opening checkout or selecting a room for purchase unless the
   user confirms the exact property, dates, guests, room, cancellation terms
   when shown, and total price.

## Reading results

- Sponsored, recommended, popular, and sale cards may appear before ordinary
  results. Label them as shown and do not treat the first card as the cheapest
  or best option without checking the sort order.
- A crossed out price, discount, points offer, or Hemat amount is not the
  payable total. Prefer a line that explicitly states the total and whether
  taxes and fees are included.
- Flight date strips and hotel property counts can change after filtering.
  Recheck the header after every filter or sort change.
- The Tanya Travie assistant entry may float over flight and hotel screens.
  Do not open it unless the user asked to use the in app assistant.

## Traps

- The home screen and flight results screen can be heavy for UI tree reading.
  If tree capture times out, use a screenshot to confirm the visible screen,
  then return to a form screen before trying label based actions again. Do not
  guess taps on a screen that could not be read.
- Hotel search forms, destination pickers, hotel results, and sort sheets were
  readable by UI tree in testing. Flight forms were readable, but flight
  results timed out during UI tree capture in the same test.
- Labels with spaces can be fragile in some shells. Prefer a stable resource
  id or a single word visible label when the automation tool supports it, and
  verify the resulting screen after the tap.
- Login, coupon, pay later, and promotion surfaces can look like ordinary
  search actions. Read the full label before tapping, especially Klaim,
  Aktivasi, TPaylater, and account entries.
- A price can be per person, per room, per night, round trip combo, or total
  stay. State only the basis the screen states. If the basis is unclear, say
  it is unclear instead of calculating a total.

# MovieBuddy: why it is needed and why it can grow

## Key stats (with sources)

| Stat | Number | Source |
|---|---|---|
| Internet users in Pakistan | 61.3M (2021) to 116M (2025), nearly double | DataReportal, Digital 2021 and 2025: Pakistan [1][2] |
| Social media users in Pakistan | 66.9M (Jan 2025) | DataReportal [2] |
| Retail payments made digitally | 92% in FY2025-26, up from 88% in FY25 | State Bank of Pakistan, Annual Payment Systems Review [3] |
| Growth in digital payments | +65% in one year (FY26) | SBP [3] |
| Growth in mobile banking users | +33% in the year to March 2025 | SBP quarterly report [4] |
| Easypaisa monthly users | 16.1M to 20M in 2025 (+24%) | Easypaisa Digital Bank 2025 results [5] |
| JazzCash monthly users | 21M (Aug 2025) | Profit / Pakistan Today [6] |
| Online movie ticketing worldwide | US$21.4B (2023) to US$45.8B (2033), 7.9% a year | Market.us [7] |
| Cinema screens in Pakistan | fell from 150 to 110 (2025); about 500 needed | Dawn [11]; Express Tribune [9] |
| Karachi cinemas shut down | Capri (2023), Atrium Saddar (2024), Universe Cineplex, Bambino, Mega Multiplex | Express Tribune [14][15]; PakistaniCinema.Net [16] |
| Karachi closures vs other cities | 4 cinemas closed in Karachi in 7 years, 2nd most in Pakistan | Express Tribune, Mar 2025 [14] |
| Fewer people coming (Karachi) | Nueplex: business halved in 2019 vs 2018; Cinepax: down 20-25% | The News on Sunday, 2019 [17] |
| Cinema seats filled | only about 20% (2023) | Dawn [18] |
| Big cinemas still running in Karachi | only 4 (Mar 2025) | PakistaniCinema.Net [16] |
| New cinemas in Karachi | 3 new cinemas announced in 2026 | Express Tribune, Apr 2026 [10] |

## Why MovieBuddy is needed

0. **Fewer people are going to the cinema in Karachi.** Nueplex said its business halved in one year and Cinepax said it fell 20-25%. Only about 1 seat in 5 is filled. Capri, Atrium, Universe Cineplex, Bambino and Mega Multiplex have all shut down, and Karachi lost 4 cinemas in 7 years (Charts 8-9). Making it easy to find a show and book a seat from your phone helps bring people back.
1. **People are already online and paying by phone.** Internet users nearly doubled in four years. 92 of every 100 retail payments are now digital, and Easypaisa and JazzCash together have about 40 million monthly users (Charts 1-3).
2. **Booking a cinema ticket is still scattered.** Every Karachi cinema (Nueplex, Cinepax, CineGold) has its own website. To compare shows you open each one separately, or go to the counter and queue. MovieBuddy puts all of them in one place, with one seat map and one way to pay.
3. **The world is moving to online tickets.** Online movie ticketing worldwide is forecast to roughly double by 2033 (Chart 4).
4. **Cinemas are coming back.** New cinemas are opening in Karachi, and experts say Pakistan needs about three times more screens than it has (Chart 5). Each new screen is another place MovieBuddy can list.
5. **It helps all three sides.** Customers book from home and skip the queue. Cinemas sell more seats, with no website of their own to build. MovieBuddy grows with every cinema it adds.

## Why MovieBuddy is scalable

1. **One server is more than enough.** In our load test, one small server handled 205 requests a second with 0% errors. Even if MovieBuddy covered every cinema in Pakistan, the estimated busiest hour would need about 15 requests a second (Chart 6).
2. **It stays fast under load.** With 40 people using it at the same moment, typical pages still loaded in about 0.24 s and the slowest 5% stayed under 1 s (Chart 7).
3. **Adding a cinema is just data.** A new cinema, hall or seat layout is added to the database. The code does not change.
4. **Fast searching built in.** Our own data structures keep searches fast as the data grows. For example, at 100,000 shows, finding a clash takes 2 µs instead of 4,400 µs.
5. **Cloud hosting that grows with us.** The website runs on Render and Vercel and the database on Neon. All three can be moved to bigger plans with a click, without changing any code.
6. **Safe to grow.** Every update is tested automatically (214 tests) before it goes live. The database itself also stops two people from booking the same seat.

## Charts

| File | Shows |
|---|---|
| chart1_internet_users.png | Internet users in Pakistan, 2021-2025 |
| chart2_digital_growth.png | How fast digital payments and mobile banking are growing |
| chart3_digital_payments.png | 92% of retail payments are digital |
| chart4_online_ticketing_market.png | Online movie ticketing worldwide, 2023-2033 |
| chart5_room_to_grow.png | Cinema screens: peak vs needed vs today vs MovieBuddy |
| chart6_capacity.png | Load needed as MovieBuddy grows vs what one server handled |
| chart7_load_test.png | Response time as more people use the site at once |
| chart8_karachi_cinemas_closing.png | Karachi cinemas that have shut down |
| chart9_karachi_audience_falling.png | Fewer people coming to Nueplex and Cinepax |

Chart 6 is an estimate. It assumes about 25% of seats are sold, 10%, 15% and then 20% of tickets are booked through MovieBuddy, 20 requests per booking, and a busiest hour with 20 times the average load. To change any number, edit `make_charts.py` and run it again.

## References

[1] DataReportal, "Digital 2021: Pakistan." https://datareportal.com/reports/digital-2021-pakistan
[2] DataReportal, "Digital 2025: Pakistan." https://datareportal.com/reports/digital-2025-pakistan
[3] Daily Times, "State Bank reports rapid growth in digital payments," Oct 2026. https://dailytimes.com.pk/1563401/state-bank-reports-rapid-growth-in-digital-payments/
[4] CW Pakistan, "Pakistan sees record mobile banking users," 2025. https://cwpakistan.com/pakistan-sees-record-22-million-mobile-banking-users-as-digital-adoption-surges/
[5] ProPakistani, "Easypaisa Digital Bank reports profit after tax of Rs 17.04 billion for 2025," Mar 2026. https://propakistani.pk/2026/03/10/easypaisa-digital-bank-reports-profit-after-tax-of-rs-17-04-billion-for-2025/
[6] Profit, "Pakistan targets 2 million digital merchants...," Aug 2025. https://profit.pakistantoday.com.pk/2025/08/16/pakistan-targets-2-million-digital-merchants-120-million-online-banking-users-15-billion-digital-transactions-by-fy26/
[7] Market.us, "Online Movie Ticketing Services Market." https://market.us/report/online-movie-ticketing-services-market
[8] Wikipedia, "Cinema of Pakistan." https://en.wikipedia.org/wiki/Cinema_of_Pakistan
[9] Express Tribune, "Film industry's revival calls for increase in digital cinemas." https://tribune.com.pk/story/1822514/4-film-industrys-revival-calls-increase-digital-cinemas/
[10] Express Tribune, "Karachi gears up for three new cinema houses," Apr 2026. https://tribune.com.pk/story/2602636/karachi-gears-up-for-three-new-cinema-houses
[11] Dawn (ICON), "The big film divide," M. K. Jawaid, 29 June 2025. https://www.dawn.com/news/1920760
[14] Express Tribune, "Pakistani cinemas shutting down at an alarming rate," 18 Mar 2025. https://tribune.com.pk/story/2534873/pakistani-cinemas-shutting-down-at-an-alarming-rate
[15] Express Tribune, "Atrium Cinemas shut down due to losses," 6 Oct 2024. https://tribune.com.pk/story/2500909/atrium-cinemas-shut-down-due-to-losses
[16] Y. Mehmood, "What should Pakistani cinema do to survive and thrive?" PakistaniCinema.Net, 17 Mar 2025. https://pakistanicinema.net/2025/03/17/what-should-pakistani-cinema-do-to-survive-and-thrive/
[17] The News on Sunday, "Will Pakistan's cinema houses stand the test of hard times as business dropped 50% in 2019." https://www.thenews.com.pk/tns/detail/621721-will-pakistans-cinema-houses-stand-the-test-of-hard-times
[18] Dawn, "Spotlight: What do cinema audiences want?" 2023. https://www.dawn.com/news/1786292/spotlight-what-do-cinema-audiences-want

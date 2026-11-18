# MovieBuddy: CEP Report Content

## 0. Title Page

- **CEP title:** Data-Structure-Driven Smart Systems for Karachi
- **Course:** CS2021 Object Oriented Data Structures, Complex Engineering Problem, Fall 2026
- **Project:** MovieBuddy: A Centralised Cinema Seat Booking System for Karachi
- **Selected option:** Own Proposal (Section 3.4)
- **Team members:** Ayan Siddiqui (25K-6066), Abdul Moeed (25K-6045)
- **Section:** BSEE-3A
- **Repository:** https://github.com/abdulmoeedahmed/moviebuddy

---

## 1. Problem Statement

Karachi is a city of more than 20 million people [1] with several cinemas run by different chains. To see what is showing, a person has to open each cinema's website one by one [2]–[4]. Each site shows its films and times in its own way, so comparing the same film across cinemas is slow.

Booking a seat is also difficult. Many people call the cinema, send money through a mobile wallet and give their name at the counter. The seat is chosen over the phone, the customer cannot see which seats are free, and the same seat can be given to two people by mistake.

The problem is to build one system where customers can see the films, showtimes and seat maps of several cinemas and book their seats online. The system must never sell one seat twice, even when two people choose it at the same time. It must not allow two shows in the same hall at the same time, and it must stay fast as the number of films, shows and bookings grows. As the CEP asks [5], the problem is modelled as objects, the objects are organised in data structures, and algorithms over them make the decisions. These are compared against a naive baseline.

The stakeholders are:
- customers, who want to compare cinemas and get a guaranteed seat;
- cinemas, who want no double bookings;
- the administrator, who checks payments.

Some needs conflict. A longer seat hold gives customers more time to pay but keeps seats away from others. Checking payments by hand is safer but slower. Table 1 lists the KPIs, constraints and assumptions.

**Table 1. Problem formulation: KPIs, constraints and assumptions**

| Type | Description |
|---|---|
| KPI | No seat sold twice |
| KPI | Fast seat check, title search and show-clash check as data grows |
| KPI | Low response time with many users at once |
| Constraint | 1 to 10 seats per booking; unpaid seats held for 10 minutes |
| Constraint | 20-minute gap between shows in one hall |
| Constraint | No online payment gateway, so wallet payments are checked by an admin |
| Assumption | Showtimes are taken from the cinemas' websites every week |
| Assumption | Customers collect printed tickets at the cinema with their booking number |

---

## 2. Related SDG

The project is linked to **SDG 9: Industry, Innovation and Infrastructure** [6]. It replaces a manual, phone-based booking process with a digital system. This brings new technology to Karachi's entertainment industry and makes the service more reliable for the public.

---

## 3. Related Work / Literature Review

Online cinema booking is common in other countries. BookMyShow [7] and District [8] in India, and Fandango [9] in the United States, show films from many cinemas in one place, with live seat maps and online payment. In Pakistan, each cinema chain shows only its own films [2]–[4], and Bookme [10] covers only some cinemas. There is no single place to compare all major cinemas in Karachi and book a seat. Mobile wallets are widely used in Pakistan [11], so wallet payment is a practical choice.

For the data structures we followed standard textbooks:
- **Show clashes:** checking whether two shows overlap is an interval scheduling problem. Keeping shows sorted by start time lets a clash be found with binary search instead of checking every show [12], [13].
- **Title search:** a sorted list with binary search, or a trie, can be used [14], [15].
- **Seat check:** hash tables give O(1) lookup, which suits checking whether a seat is taken [15].
- **Sorting:** merge sort takes O(n log n) time, while insertion sort takes O(n²) [13].

Checks in the program alone cannot stop two people booking the same seat at the same moment. PostgreSQL provides unique indexes and exclusion constraints that the database enforces itself [16], and our system uses them as a final safety check.

---

## 4. Solution / Method

### 4.1 Possible solutions

We considered three ways to solve the problem (Table 2):

1. **A listing website** that only shows each cinema's films and showtimes and sends the customer to the cinema to book. It is simple, but it does not fix the booking problem: seats are still booked by phone and can still be given to two people.
2. **Connecting directly to each cinema's own booking system**, as large platforms do abroad [7]. This would give live seats, but Karachi's cinemas do not offer a public booking system to connect to.
3. **Our own booking system**, with real seat maps, seat holds and payments checked by an admin.

We chose the third because it solves both parts of the problem and can be built without help from the cinemas. It also includes the frontend, backend and DevOps pipeline the CEP requires [5].

**Table 2. Possible solutions**

| Solution | Advantages | Disadvantages |
|---|---|---|
| 1. Listing website only (no booking) | Simple to build | Booking still by phone; double booking still possible |
| 2. Connect to each cinema's booking system | Live seat data from the cinema | Not possible: cinemas offer no public system to connect to |
| **3. Our own booking system (chosen)** | Compare and book in one place; no double booking; works without the cinemas' help | Payments checked by hand; showtimes updated weekly |

### 4.2 Architecture

Figure 1 shows the system and how it is deployed. The website sends requests to the backend, which saves data in the database. Every update pushed to GitHub is tested automatically and then deployed.

*[Insert figure1_architecture.svg]*
**Figure 1.** System architecture and deployment. Solid arrows show requests; dashed arrows show testing and deployment.

### 4.3 Object-oriented design

Figure 2 is the UML class diagram.
- **Encapsulation:** `SeatMatrix` keeps its seats private, and they can only be changed through its methods.
- **Inheritance:** `SeatCategory` is an abstract class with four seat types under it, and `IntervalSchedule` has two subclasses.
- **Polymorphism:** each seat type works out its own price, and each schedule gives its own clash message.

*[Insert figure2_uml_class.svg]*
**Figure 2.** UML class diagram. A hollow triangle means inheritance; a diamond means composition.

Figure 3 is the sequence diagram for booking seats. The chosen seats are checked first, then the customer's other bookings, and then the booking is saved with a 10-minute hold.

*[Insert figure3_sequence.svg]*
**Figure 3.** UML sequence diagram: booking seats.

### 4.4 Data structures

Table 3 shows the main data structures, the alternatives we compared and the Big-O of each. We wrote all of them ourselves.

**Table 3. Data-structure justification**

| Component | Alternative | Final choice | Big-O |
|---|---|---|---|
| Seat check | Search a list of taken seats, O(n) | Hash set of taken seats | O(1) |
| Show clash check | Compare with every show, O(n) | Sorted list + binary search | O(log n) |
| Title search | Check every title, O(n) | Sorted index + binary search | O(log n) |
| Best seats | Check every group of seats again | Sliding window over each row | O(rows × seats) |
| Sorting | Insertion sort, O(n²) | Merge sort | O(n log n) |

### 4.5 Tools used

**Table 4. Tools used**

| Part | Tools |
|---|---|
| Frontend | React, Vite [17] |
| Backend | Python, FastAPI [18] |
| Database | PostgreSQL |
| DevOps | Git, GitHub Actions, Docker [19], [20] |
| Hosting | Render, Vercel, Neon |

---

## 5. Results

### 5.1 Naive baseline vs improved solution

Each data structure was compared with its simple alternative on the same data. Table 5 shows the time per operation at the largest input size.

**Table 5. Baseline vs improved solution (time per operation)**

| Operation | Input size | Baseline | Improved | Faster by |
|---|---|---|---|---|
| Title search | 100,000 titles | 46.37 ms | 0.018 ms | 2,590× |
| Show clash check | 100,000 shows | 4.43 ms | 0.002 ms | 2,209× |
| Seat check | 30,000 seats | 0.674 ms | 0.004 ms | 181× |
| Sorting | 3,000 items | 191.4 ms | 4.1 ms | 47× |

### 5.2 Runtime vs input size

Table 6 shows how the time changes as the input grows. The baseline time grows in step with the input, as O(n) predicts, while the improved method barely changes, as O(log n) predicts.

**Table 6. Measured time (microseconds) against input size**

| Input size (n) | Title search: scan | Title search: index | Clash check: scan | Clash check: schedule |
|---|---|---|---|---|
| 100 | 27.5 | 3.7 | 4.1 | 0.9 |
| 1,000 | 279.5 | 4.7 | 41.6 | 1.3 |
| 10,000 | 2,817.1 | 6.6 | 303.6 | 1.6 |
| 100,000 | 46,368.9 | 17.9 | 4,427.8 | 2.0 |

### 5.3 Load test

Table 7 shows the throughput and 95th-percentile response time as more users use the system at the same time. No request failed.

**Table 7. Load-test results**

| Concurrent users | Throughput (requests/s) | 95th-percentile latency (ms) |
|---|---|---|
| 1 | 115 | 15 |
| 5 | 205 | 40 |
| 10 | 185 | 121 |
| 20 | 143 | 406 |
| 40 | 118 | 968 |

### 5.4 Frontend screenshots

- **Figure 4.** Home page (screenshot_01_home.png)
- **Figure 5.** Seat selection (screenshot_05_seat_map.png)
- **Figure 6.** Payment (screenshot_06_payment.png)
- **Figure 7.** Ticket (screenshot_08_ticket_stack.png)
- Extra: Film page with showtimes (screenshot_03_movie.png); Admin payments to check (screenshot_09_admin_payments.png)

### 5.5 Trade-offs, limitations and stakeholder impact

- Payments are checked by an admin because there is no payment gateway, so customers wait a little for their ticket.
- Showtimes are updated weekly, so last-minute changes at a cinema may not show straight away.
- The free hosting sleeps when not used, so the first visit can be slow.
- Customers get one place to compare cinemas and a guaranteed seat; cinemas get no double bookings.

---

## 6. Conclusion / Future Direction

MovieBuddy brings the films, showtimes and seat maps of four Karachi cinemas into one website where customers can choose and book their seats. The problem was modelled with classes that use encapsulation, inheritance and polymorphism, and the main operations use data structures we implemented ourselves. Compared with the naive baselines they were up to about 2,500 times faster, and the measured times matched the expected Big-O. The database makes sure no seat is sold twice, and the system is tested and deployed automatically on every update.

In future, working directly with cinemas would give live seat data instead of weekly updates. A payment gateway would let tickets be confirmed instantly, without an admin.

---

## 7. References

[1] Pakistan Bureau of Statistics, "7th Population and Housing Census 2023." [Online]. Available: https://www.pbs.gov.pk/
[2] Nueplex Cinemas, "Showtimes." [Online]. Available: https://nueplex.com/
[3] Cinepax, "Now Showing." [Online]. Available: https://web.cinepax.com/
[4] Raiha CineGold Plex, "Showtimes." [Online]. Available: https://www.cinegoldplex.com/
[5] FAST-NUCES Karachi, Electrical Engineering Dept., "Complex Engineering Problem, CS2021 Object Oriented Data Structures," Sept. 2026.
[6] United Nations, "Goal 9: Industry, Innovation and Infrastructure." [Online]. Available: https://sdgs.un.org/goals/goal9
[7] BookMyShow. [Online]. Available: https://in.bookmyshow.com/
[8] District by Zomato, "Movies." [Online]. Available: https://www.district.in/movies/
[9] Fandango, "Movie Tickets and Showtimes." [Online]. Available: https://www.fandango.com/
[10] Bookme.pk, "Movie Tickets." [Online]. Available: https://bookme.pk/cinema
[11] State Bank of Pakistan, "Payment Systems Review." [Online]. Available: https://www.sbp.org.pk/psd/
[12] J. Kleinberg and É. Tardos, *Algorithm Design*. Boston, MA: Pearson, 2006.
[13] T. H. Cormen, C. E. Leiserson, R. L. Rivest and C. Stein, *Introduction to Algorithms*, 4th ed. Cambridge, MA: MIT Press, 2022.
[14] D. E. Knuth, *The Art of Computer Programming, Vol. 3: Sorting and Searching*, 2nd ed. Addison-Wesley, 1998.
[15] M. T. Goodrich, R. Tamassia and M. H. Goldwasser, *Data Structures and Algorithms in Python*. Hoboken, NJ: Wiley, 2013.
[16] PostgreSQL Global Development Group, "PostgreSQL Documentation: Constraints." [Online]. Available: https://www.postgresql.org/docs/current/ddl-constraints.html
[17] Meta Platforms, "React Documentation." [Online]. Available: https://react.dev/
[18] S. Ramírez, "FastAPI Documentation." [Online]. Available: https://fastapi.tiangolo.com/
[19] GitHub, "GitHub Actions Documentation." [Online]. Available: https://docs.github.com/en/actions
[20] Docker Inc., "Docker Documentation." [Online]. Available: https://docs.docker.com/

---

## Individual Contribution

| Member | Tasks |
|---|---|
| Ayan Siddiqui (25K-6066) | (to be filled in) |
| Abdul Moeed (25K-6045) | (to be filled in) |

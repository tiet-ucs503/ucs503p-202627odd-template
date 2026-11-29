# Week 3: Moving CityServe Closer to Reality

Karan

## Where we wanted to get

Until now, CityServe had been running with sample vendors. That was fine for showing the concept, but it didn't tell us how the platform would cope with real businesses. So this week our team had two things to work on: gathering genuine local data and taking a critical second look at the interface.

## Finding real businesses

We began with Patiala, since our first target was the area in and around Thapar. It made sense to start close to home before thinking any bigger.

We put the business details we collected into a CSV file. It spans several kinds of everyday services, such as electricians, plumbers, mechanics, tailors, salons, laundry and repair work.

For each business, the fields we looked at were:

- **Identity:** its name, category and subcategory
- **Location:** address, locality, city and coordinates
- **Reach:** contact details, plus a website if there was one
- **Reputation:** rating and review count
- **Traceability:** where the information came from, and the Place ID when we could get it

## Making the data usable

Gathering the details was only part of the job. A spreadsheet full of entries isn't of much use to an application unless it follows a consistent format, so we worked on organising it properly.

This also got us thinking about how each column fits into CityServe's own structure. A business in our file could later become a vendor (or partner) on the platform. Its category could help users filter and discover services, while its rating could help them compare options. Location stood out to us in particular, because showing people relevant services nearby is one of the main reasons for CityServe to exist.

## Rethinking the interface

Alongside the data work, we went back through our earlier prototype. Some of its sections had helped us explain the idea, but a real user wouldn't necessarily need them while looking for a service.

That led us to start making a few changes:

- trimming or simplifying parts that weren't needed
- arranging service categories more sensibly, in line with the ones in our dataset
- presenting vendor details so they're easier to read
- making the path to finding a local service smoother
- getting the screens ready to display vendor information dynamically later on

With these changes, the frontend started moving from something meant for demonstration towards something a person could actually use.

## Linking it all together

One thing became clear to us: the CSV can't just sit on the side. We also don't want to type vendor details into the frontend by hand. Our aim is for the records to live in a database and for the application to fetch them from there. Search, filters, ratings and location details could then all rely on the same source.

The route we started working towards is this:

1. Collect local business information
2. Structure it as a dataset
3. Load it into the database
4. Let the CityServe backend retrieve it
5. Show it to users on the interface

Later, service records and user interactions can be connected in a similar way.

## What we took away

The biggest lesson this week was that a prototype can appear to work and still be far from working with real information. Once actual businesses were involved, we had to think much harder about consistency, categories, locations and how a vendor should be represented in the app.

The UI review taught us something too: more components don't automatically make a better product. What matters is that users see the right information when they need it.

We ended the week with a more realistic set of vendor data and a clearer idea of how the interface should look and behave. Both give us a stronger base for connecting the frontend to real application data in the coming weeks.

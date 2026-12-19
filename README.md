# Fantasy Football Start/Sit Optimizer

#### Video Demo: <https://www.youtube.com/watch?v=lfmiNb1jedo>

#### Description:

I am a big fantasy football fan, and I play in two competitive Sleeper leagues that I take seriously. Every week I have to decide which of my players to start and which to leave on the bench, and in the fantasy playoffs one wrong decision can end a season. Checking projections, injury reports, bye weeks and weather for every player takes a long time, so I wanted one tool that pulls all of that information together and recommends a lineup. The Fantasy Football Start/Sit Optimizer is a Flask web application that does this for any Sleeper team.

To use it, you paste your Sleeper league URL, enter your Sleeper username and, if you want, choose a week from 1 to 18. The app finds your team, gives every player an adjusted score, fills your league's own lineup slots with the best players, and explains each decision. Starters appear in a "Start" table and everyone else in a "Sit" table. Each row shows the player's opponent, injury status, weather, Sleeper projection and adjusted score, and the "Why" column says how far ahead of or behind the next best option each player is. Decisions closer than one point are highlighted in yellow as close calls. Below the tables, the app writes a short summary of the lineup, and it can also add an AI-written overview. Every result is saved, so you can return to it on the History page. The app is read-only and never asks for a Sleeper password.

##### How it works

When the form is submitted, the app first checks that the URL is a Sleeper league link, that the username is valid, and that the week is between 1 and 18. If something is wrong, it shows an error page that explains the problem instead of crashing.

Next, it uses the Sleeper API to look up the user's ID, the league's settings and every roster in the league, and it picks the roster whose owner ID matches the user. If no week was chosen, it asks Sleeper for the current NFL week. It then loads each player's name, position, team and injury status, and gets the week's projections, the NFL schedule and the 50 players added most often in the last day.

For each game, the app checks the home team's stadium in its database. Indoor stadiums are skipped, and for outdoor stadiums it asks the Open-Meteo weather API for the forecast. Each player is then scored, the lineup is built, the reasons and summary are written, and the whole result is saved to the database before the lineup page is shown.

##### The scoring formula

Each player's score is calculated as:

score = projection × injury factor × wind factor × rain-or-snow factor + trending bonus

The projection comes from Sleeper and matches the league's scoring: standard, half-PPR or PPR, depending on how many points the league gives per reception. A player who is on bye, out, on injured reserve, on the PUP list or suspended scores 0. A Questionable player is multiplied by 0.85, and a Doubtful player by 0.30. If the wind at an outdoor game is 15 mph or more, quarterbacks, wide receivers and tight ends are multiplied by 0.93, and kickers by 0.85. If there is at least half an inch of rain or an inch of snow, wide receivers and tight ends are multiplied by 0.95, while running backs are multiplied by 1.03, because teams usually run more in bad weather. Players who are among Sleeper's 50 most-added get a bonus of half a point, added after the multipliers.

For example, in my league Jayden Daniels was projected for 18.0 points. He had no injury and only 7 mph of wind, so the multipliers did not change his score, but he was trending, so his score became 18.5. That put him 0.2 points ahead of Cam Ward, so the app started Daniels and marked the decision as a close call.

These numbers were suggested by Claude as reasonable starting estimates. They are not proven facts about football, which is why they are all kept together at the top of `scoring.py`, where they are easy to adjust.

##### Files

`app.py` is the main Flask application. The `/` route shows the form and, when it is submitted, runs every step described above and saves the result. `/lineup/<id>` loads a saved result from the database and shows it, and `/history` lists every saved lineup. The `apology` function shows error messages. `app.py` also creates the database from `schema.sql` the first time the app runs.

`sleeper.py` contains every function that gets data from Sleeper. `fetch` makes each web request and returns `None` if anything goes wrong, so one failed request does not crash the app. Other functions read the league ID from a URL, look up the user, league and roster, and get projections, the schedule and trending players. `get_players` downloads Sleeper's full player list at most once a day and stores it in the database.

`weather.py` looks up the home team's stadium in the database. If the stadium is outdoors, it asks Open-Meteo for the hourly forecast on game day and averages the wind and adds up the rain and snow from 1 p.m. to 8 p.m. local time.

`scoring.py` holds the scoring settings and four functions. `score_player` applies the formula to one player and records each adjustment. `build_lineup` fills the lineup slots. `add_comparisons` writes the reason for each player and marks the close calls, and `write_overview` writes the summary at the bottom of the page.

`ai.py` sends the finished lineup to an AI service and asks for a short explanation. It works with OpenAI or with Google's Gemini, depending on the settings described below. If no API key is set, or the request fails, it returns nothing and the rest of the page still works.

`schema.sql` creates three tables. `players` stores Sleeper's player list. `stadiums` stores the city, latitude, longitude and roof type of all 32 home stadiums, and is filled in by this file. `analyses` stores each saved lineup as JSON, along with the league ID, username, season, week and the time it was created.

The `templates` folder holds the HTML pages. `layout.html` is the shared page frame with the navigation bar and footer. `index.html` is the form, `lineup.html` shows a result, `history.html` lists saved results, and `apology.html` shows errors. `static/styles.css` styles the pages, and `test_scoring.py` uses pytest to check the scoring formula, the lineup builder and the league URL check.

##### Design choices

The first choice was how to handle Sleeper's player list. It contains every NFL player and is too large to download for every request, and Sleeper asks developers to download it no more than once a day. The app stores it in SQLite and refreshes it daily. The cost is that injury statuses can be a few hours out of date and the first lineup of each day is slow, but later lineups load quickly.

The second choice was how to fill the lineup. The app fills slots that accept only one position, such as QB, RB and WR, before flexible slots, so FLEX gets the best player left over. This is simple and gives the best lineup in most leagues. In a league with both a WR/RB slot and a WR/TE slot, filling them in order can occasionally miss a slightly better combination, which is listed below as a limitation.

The third choice was how to show missing data. If Sleeper has no projection for a player, the app shows "Unknown" instead of 0, because missing information is different from expecting a player to score nothing. Players with an unknown score are never started over players with a real score.

The last choice was the role of the AI. The formula chooses the lineup, and the AI only explains it. This means the recommendation is the same every time for the same data, it can be tested, and the app still works without an API key. The AI is told to use only the facts it is given, but because AI can still make mistakes, the table is always the source of truth.

##### Known limitations

Sleeper does not document its projection and schedule URLs, so they could change. Sleeper also does not give kickoff times, so weather is an afternoon average, and international games use the home team's usual stadium. Past weeks use today's roster, so today's injuries and trending players are ignored for them. Leagues with individual defensive player slots are not supported.

##### Next steps

Next, I would like to add a waiver wire tool that recommends the best available player to pick up based on what my roster needs.

#### How to run

```
pip install -r requirements.txt
flask run
```

The AI overview is optional. To use Gemini, set `AI_API_KEY`, `AI_URL` and `AI_MODEL` in the terminal before running `flask run`. To use OpenAI, set only `AI_API_KEY`. Run the tests with `pytest`.

#### Use of AI

This project was written with the help of Claude (Anthropic). 

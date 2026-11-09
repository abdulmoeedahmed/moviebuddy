// Official posters for films that have one published (images hosted on
// Wikipedia). Used when the database has no poster_url for a film; a poster
// set in the admin panel always takes priority.
// Same links as database/migrations/004_posters.sql.
const WIKI = 'https://upload.wikimedia.org/wikipedia/en/';

export const BUILT_IN_POSTERS = {
  'the-cat-in-the-hat':
    WIKI + 'e/e4/The_Cat_in_the_Hat_%282026_film_poster%29.png',
  'clayface':
    WIKI + '4/4f/Clayface_%28film%29_poster.jpg',
  'street-fighter':
    WIKI + 'd/d4/Street_Fighter_2026_film_poster.jpeg',
  'hexed':
    WIKI + '7/72/Hexed_poster.jpg',
  'avengers-doomsday':
    WIKI + 'e/ee/Avengers_Doomsday_poster.jpg',
  'the-hunger-games-sunrise-on-the-reaping':
    WIKI + 'd/da/The_Hunger_Games_-_Sunrise_on_the_Reaping_poster.jpg',
};

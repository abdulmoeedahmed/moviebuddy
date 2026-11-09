// Official posters for films that have one published (images hosted on
// Wikipedia, or on Cinepax / The Numbers where Wikipedia has none). Used when the database has no poster_url for a film; a poster
// set in the admin panel always takes priority.
// Same links as database/migrations/004_posters.sql and 005_lineup_nov_2026.sql.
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
  'hope':
    WIKI + '0/03/Hope_%282026_film%29_poster.png',
  'drummer-boy':
    WIKI + '0/08/DrummerBoy.jpeg',
  'ebenezer':
    WIKI + 'c/ca/Ebenezer_poster.jpg',
  'how-to-rob-a-bank':
    WIKI + '9/92/How_to_Rob_a_Bank_poster.jpg',
  'i-play-rocky':
    WIKI + '5/5e/I_Play_Rocky_poster.png',
  'wildwood':
    WIKI + 'a/aa/Wildwood_2026_poster.jpg',
  'hershey':
    WIKI + '8/88/Hershey_poster.jpg',
  'focker-in-law':
    WIKI + '3/33/Focker_In-Law_poster.jpg',
  'ghost-school':
    'https://cinepax.com/CDN/media/entity/get/FilmPosterGraphic/HO00002505',
  'the-colour-of-my-heart':
    'https://cinepax.com/CDN/media/entity/get/FilmPosterGraphic/HO00002321',
  'the-canvas':
    'https://media.the-numbers.com/images/movie-posters/Canvas-The-(2026).jpg',
};

// Films with no poster released yet but an official title logo: drawn as a
// dark poster with the logo in the middle.
export const BUILT_IN_LOGOS = {
  'frozen-iii': WIKI + 'a/a5/Frozen_3_logo.png',
};

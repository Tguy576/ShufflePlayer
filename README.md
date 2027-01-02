# ShufflePlayer

A music player for your own MP3s. It runs on your PC, and your iPhone downloads the songs from it to play them offline.

<p>
  <img src="screenshots/library.png" width="200" alt="Your Library: folders with their pictures and song counts, and the mini player">
  <img src="screenshots/now-playing.png" width="200" alt="Now Playing: folder picture, song title, Smart shuffle, sleep timer, lyrics and playback buttons">
  <img src="screenshots/equalizer.png" width="200" alt="Equalizer: ten sliders from 31 Hz to 16 kHz with the Bass boost preset">
  <img src="screenshots/lyrics.jpg" width="200" alt="Lyrics that follow the song, with the lines sung so far lit up">
</p>

## New in 1.26.1.17 BETA

- **Fixed: pressing Play could do nothing:** if the phone doesn't open the song right away, the app now notices within about 2 seconds and keeps trying in other ways. Before, it could stop after one try.
- **Pressing Play again helps:** if nothing is heard yet, a second press starts the song again. Before, it counted as a pause.
- **Taking out an AirPod while paused:** if that stops the silence that keeps the app awake, the app puts it back, so Play keeps working.
- **Playback fixes list:** it now also says whether the fix worked, and after how many seconds.

### 1.26.1.16 BETA

- **Buttons are easier to hit:** the area you can tap is bigger around small buttons. The buttons themselves look the same, and no button takes its neighbour's taps.
- **Song slider and volume:** you can grab them from around the knob.
- **Fixed:** on many iPhones the song slider was squashed to a few pixels high, because Now Playing didn't quite fit. Now the picture gets a little smaller instead.
- **Mini player:** a tap just above or below its buttons no longer opens the big player.
- **Song lists and colours:** the rows are slightly taller, and the colours are a little further apart.

### 1.26.1.15 BETA

- **A–B session:** a new speed is heard about 10 times sooner, and a repeating part is ready sooner.
- **A–B and ✂ editor:** open much sooner for the song that's playing when the equalizer or even volumes are on, and for a song you just edited.
- **✂ editor:** Play sounds exactly like the finished song. You used to hear about 0.1 seconds of each part you cut.
- **Even out song volumes:** measuring a new song no longer holds up the screen.
- **Equalizer:** going from the regular to the advanced one is quicker.

### 1.26.1.14 BETA

- **Even out song volumes** now evens out each equalizer section by itself: bass, voices, treble and the rest. Your equalizer is added on top, the same for every song.
- **Fixed:** with a big bass boost some songs were louder than others.

### 1.26.1.13 BETA

- **Fixed:** after typing in a search box, tapping far above the mini-player could open the big player.

### 1.26.1.12 BETA

- **The A–B player has its own timeline:** it starts at A (0:00) and ends at B, as if the part were a song of its own. The lock screen shows it too.
- **The part is never saved:** it's deleted as soon as you end the session or change A or B.
- **Fixed:** pausing right after opening the app could, rarely, send the song back to the beginning.
- A song that doesn't open the first time is tried again before it's skipped.
- **Fixed:** picking another song while one was still loading could start it at the wrong spot.

### 1.26.1.11 BETA

- **Fixed:** going from the regular to the advanced equalizer could play the song twice at the same time.

### 1.26.1.10 BETA

- **A–B session:** a Reset button goes straight back to A, and the editor lets you choose Repeat or Stop at B.
- **⋯ menu:** opens up to the middle of the screen.
- **Song slider:** the played part is white on the lyrics screen and in the advanced equalizer too.
- **⚠️ (song isn't in a folder):** the buttons at the top and the mini player work while its box is open.

Everything from earlier versions is in the app under Settings → About.

## Loop part of a song

Tap **A–B** next to ☆ on Now Playing, place two spots, and that part plays on its own with a timeline from A to B, at any speed from 0.01x to 10x.

<p>
  <img src="screenshots/ab-session.png" width="200" alt="A–B session: speed, Reset, Edit placement and End Session, with a timeline that runs from A to B">
  <img src="screenshots/ab-editor.png" width="200" alt="A–B editor: spots A and B on the waveform, and the choice between Repeat and Stop at B">
</p>

## Using it

- **Setting it up:** open `SETUP-GUIDE.html`
- **Updating:** open `UPDATE-GUIDE.html`
- **Changing the code:** see [dev/README.md](dev/README.md)

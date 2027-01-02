import os; DEV=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); APP=os.path.dirname(DEV)
def go(f, reps):
    s=open(DEV+'/base/'+f,encoding='utf-8',newline='').read(); cr='\r\n' in s; s=s.replace('\r\n','\n')
    for a,b in reps: assert s.count(a)==1,(f,s.count(a),a[:60]); s=s.replace(a,b)
    open(APP+'/'+f,'w',encoding='utf-8',newline='').write(s.replace('\n','\r\n') if cr else s)
go('UPDATE-GUIDE.html',[(' Shuffle Player 1.26.1.4 BETA is running.',' Shuffle Player 1.26.1.17 BETA is running.')])
go('SETUP-GUIDE.html',[('<h2 id="new12614">','''<h2 id="new126117">What's new in 1.26.1.17 BETA</h2>
<ul>
  <li><b>Fixed: pressing Play could do nothing:</b> if the phone doesn't open the song right away, the app now notices within about 2 seconds and keeps trying in other ways. Before, it could stop after one try.</li>
  <li><b>Pressing Play again helps:</b> if nothing is heard yet, a second press starts the song again. Before, it counted as a pause.</li>
  <li><b>Taking out an AirPod while paused:</b> if that stops the silence that keeps the app awake, the app puts it back, so Play keeps working.</li>
  <li><b>Playback fixes list:</b> it now also says whether the fix worked, and after how many seconds.</li>
</ul>
<h2 id="new126116">What's new in 1.26.1.16 BETA</h2>
<ul>
  <li><b>Buttons are easier to hit:</b> the area you can tap is bigger around small buttons. The buttons themselves look the same, and no button takes its neighbour's taps.</li>
  <li><b>Song slider and volume:</b> you can grab them from around the knob.</li>
  <li><b>Fixed:</b> on many iPhones the song slider was squashed to a few pixels high, because Now Playing didn't quite fit. Now the picture gets a little smaller instead.</li>
  <li><b>Mini player:</b> a tap just above or below its buttons no longer opens the big player.</li>
  <li><b>Song lists and colours:</b> the rows are slightly taller, and the colours are a little further apart.</li>
</ul>
<h2 id="new126115">What's new in 1.26.1.15 BETA</h2>
<ul>
  <li><b>A–B:</b> a new speed is heard about 10 times sooner, and a repeating part is ready sooner.</li>
  <li><b>A–B and ✂ editor:</b> open much sooner for the song that's playing when the equalizer or even volumes are on, and for a song you just edited.</li>
  <li><b>✂ editor:</b> Play sounds exactly like the finished song. You used to hear about 0.1 seconds of each part you cut.</li>
  <li><b>Even out song volumes:</b> measuring a new song no longer holds up the screen.</li>
  <li><b>Equalizer:</b> going from the regular to the advanced one is quicker.</li>
</ul>
<h2 id="new126114">What's new in 1.26.1.14 BETA</h2>
<ul>
  <li><b>Even out song volumes</b> now evens out each equalizer section by itself (bass, voices, treble and the rest). Your equalizer is added on top, the same for every song.</li>
  <li><b>Fixed:</b> with a big bass boost some songs were louder than others.</li>
</ul>
<h2 id="new126113">What's new in 1.26.1.13 BETA</h2>
<ul>
  <li><b>Fixed:</b> after typing in a search box, tapping far above the mini player could open the big player.</li>
</ul>
<h2 id="new126112">What's new in 1.26.1.12 BETA</h2>
<ul>
  <li><b>The A–B player has its own timeline:</b> it starts at A (0:00) and ends at B, as if the part were a song of its own. The lock screen shows it too.</li>
  <li><b>Fixed:</b> pausing right after opening the app could, rarely, send the song back to the beginning.</li>
  <li>A song that doesn't open the first time is tried again before it's skipped.</li>
  <li><b>The part is never saved:</b> it's deleted as soon as you end the session or change A or B.</li>
</ul>

<h2 id="new126111">What's new in 1.26.1.11 BETA</h2>
<ul>
  <li><b>Fixed:</b> going from the regular to the advanced equalizer could play the song twice at the same time.</li>
</ul>

<h2 id="new126110">What's new in 1.26.1.10 BETA</h2>
<ul>
  <li><b>A–B has a Reset button</b> next to the speed: it goes straight back to A.</li>
  <li><b>Repeat or Stop at B:</b> choose it in the A–B editor. With <b>Stop at B</b> the part plays once and stops; press play to hear it again from A.</li>
  <li><b>The ⚠️ box</b> no longer blocks the buttons at the top and the mini player.</li>
  <li><b>The ⋯ menu</b> opens up to the middle of the screen.</li>
  <li><b>The song slider</b> on the lyrics screen and in the advanced equalizer shows the part that has played in white.</li>
</ul>

<h2 id="new12619">What's new in 1.26.1.9 BETA</h2>
<ul>
  <li><b>Tap ⚠️</b> in front of a song to see what it means: the song isn't in a folder. Tap anywhere to close the little box.</li>
</ul>

<h2 id="new12618">What's new in 1.26.1.8 BETA</h2>
<ul>
  <li><b>⚠️ in front of a song</b> means it isn't in any folder. You see it in All Songs and in the Songs view on the main menu. Add the song to a folder (⋯ → <b>Add to folders</b>) and it goes away.</li>
  <li><b>Fixed:</b> the numbers above the equalizer sliders no longer run into each other.</li>
  <li><b>Fixed:</b> in the advanced equalizer on small iPhones, the text at the bottom covered the buttons.</li>
</ul>

<h2 id="new12617">What's new in 1.26.1.7 BETA</h2>
<ul>
  <li><b>Loop part of a song:</b> the new <b>A–B</b> button next to ☆ on Now Playing. Place two spots in the editor, tap Finish, and that part plays in its own player until you tap <b>End Session</b>.</li>
  <li><b>The session has its own speed</b>, from 0.01x to 10x, in hundredths.</li>
  <li><b>The waveform slides with your finger</b> in the timeline editors instead of being drawn again for every movement.</li>
  <li>The settings "A–B loop button" and "Folder for loose songs" are gone.</li>
</ul>

<h2 id="new12616">What's new in 1.26.1.6 BETA</h2>
<ul>
  <li><b>Fixed:</b> reopening the app in the middle of a song showed your spot for a moment, then went back to the beginning. (This came with 1.26.1.5.)</li>
</ul>

<h2 id="new12615">What's new in 1.26.1.5 BETA</h2>
<ul>
  <li><b>Faster everywhere.</b> Long song lists open, search and sort without the wait, and the app opens straight away when your PC is asleep or can't be reached.</li>
  <li><b>Syncing when nothing changed is almost free.</b> The first download is faster too: three songs at a time.</li>
  <li><b>Songs with an equalizer, volume leveling or cuts are ready sooner.</b> Going back with ⏮ or repeating a song uses the finished version instead of making it again. This needs iOS 16.4 or newer for the full speed; older iPhones work as before.</li>
</ul>

<h2 id="new12614">'''),
 ('  <li><b>A–B loop</b>: turn on in Settings → Player. An <b>A–B</b> button appears on Now Playing. Each time you turn it on, you pick A, B, and whether to repeat or stop at B.</li>','  <li><b>A–B</b> (next to ☆ on Now Playing): loops part of a song. Slide the timeline to a spot and tap <b>Set</b>, do the same for the second spot, then tap <b>Finish</b>. Choose <b>Repeat</b> or <b>Stop at B</b> there too. The part plays in its own player, with a timeline from A to B and a speed from 0.01x to 10x. <b>Reset</b> goes straight back to A. <b>Edit placement</b> goes back to the editor; <b>End Session</b> goes back to the normal player.</li>'),
 ("so every song plays at about the same loudness. The app measures each song's average loudness (ignoring silence) and turns loud songs down and quiet songs up, with a limiter so boosted songs don't crackle.","so every song plays equally loud. The app measures each song once, in the same 10 sections as the equalizer (ignoring silence), and evens out each section by itself: a song with too much bass gets less bass, not quieter voices. Your equalizer is added on top, the same for every song, with a limiter so boosted songs don't crackle."),
 ("  <li>A song is never raised by more than 12 dB or lowered by more than 15 dB, so extremely quiet recordings stay a little quieter, without distortion.</li>","  <li>A section is raised by 9 dB at most, so a song with hardly any bass keeps its light bass instead of getting rumble.</li>"),
 ("<td><b>Even out song volumes</b></td><td>Plays every song at about the same loudness. Off by default.</td>","<td><b>Even out song volumes</b></td><td>Plays every song equally loud, with each equalizer section evened out by itself. Off by default.</td>"),
 ("Appears when you change a library setting (loose-song folder, file types, port).","Appears when you change a library setting (file types, port)."),
 ("<tr><td><b>Folder for loose songs</b></td><td>Songs dropped straight into the <code>music</code> folder (not inside a folder) are moved into this folder.</td></tr>\n","")])
print('guides ok')

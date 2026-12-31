#!/bin/bash
# Real songs for even.js and evenlive.js, into dev/tmp/songs (not in the repository). From librosa's example recordings (Creative Commons) and MDN's web audio examples.
D="$(cd "$(dirname "$0")/.." && pwd)/tmp/songs"; mkdir -p "$D/w"; cd "$D" || exit 1
R=https://raw.githubusercontent.com; L=$R/librosa/data/main/audio; M=$R/mdn/webaudio-examples/main
get(){ [ -s "$1" ] || curl -sfg -o "$1" "$2" || { rm -f "$1"; echo "could not get $1"; }; }
get vibeace.ogg "$L/Kevin_MacLeod_-_Vibe_Ace.hq.ogg"; get choice.ogg "$L/admiralbob77_-_Choice_-_Drum-bass.hq.ogg"; get fishin.ogg "$L/Karissa_Hobbs_-_Lets_Go_Fishin.hq.ogg"
get nutcracker.ogg "$L/Kevin_MacLeod_-_P_I_Tchaikovsky_Dance_of_the_Sugar_Plum_Fairy.hq.ogg"; get brahms.ogg "$L/Hungarian_Dance_number_5_-_Allegro_in_F_sharp_minor_(string_orchestra).hq.ogg"
get waltz.ogg "$L/147793__setuniman__sweet-waltz-0i-22mi.hq.ogg"; get ragtime.ogg "$L/442789__lena-orsa__happy-music-pistachio-ice-cream-ragtime.hq.ogg"
get viper.mp3 "$M/audio-analyser/viper.mp3"; get outfox.mp3 "$M/audio-basics/outfoxing.mp3"; for p in leadguitar horns clav drums bassguitar; do get $p.mp3 "$M/multi-track/$p.mp3"; done
c(){ ffmpeg -loglevel error -y "$@"; }
for f in brahms.ogg choice.ogg fishin.ogg nutcracker.ogg ragtime.ogg vibeace.ogg waltz.ogg outfox.mp3 viper.mp3; do c -i $f -t 100 -ar 44100 -ac 2 w/${f%.*}.wav; done
for m in "bassy 2.2" "thin 0.25"; do set -- $m; c -i leadguitar.mp3 -i horns.mp3 -i clav.mp3 -i drums.mp3 -i bassguitar.mp3 -filter_complex "[4]volume=$2[b];[0][1][2][3][b]amix=5:normalize=0,volume=0.45,alimiter=limit=0.95" -ar 44100 -ac 2 w/band-$1.wav; done
c -i w/fishin.wav -af "volume=-6dB,bass=g=9:f=100" w/fishin-bassmix.wav; c -i w/fishin.wav -af "bass=g=-9:f=100" w/fishin-thinmix.wav; c -i w/fishin.wav -af "volume=-10dB" w/fishin-quiet.wav; ls w

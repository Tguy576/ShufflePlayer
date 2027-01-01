# ===== 1.26.1.16: easier to hit. Every button's tap area grows to 44 x 44 (Apple's minimum) where there's room; the buttons themselves look the same. Measured by bench/touch.js =====
import json as _j
R("    max-width: 90vw; text-align: center; }\n</style>", """    max-width: 90vw; text-align: center; }
  /* ---------- Touch screens: tap areas ----------
     An invisible edge around each button, up to 44 x 44 but never further than --gx / --gy: half the space to its neighbour, so nothing takes
     another button's taps. :where() keeps it weaker than every other rule here. */
  @media (pointer: coarse) {
    :where(.round, .chip, .pill, .seg button, .back, .shuffle-label, .swatches button, .ce-palette button, .grid button, .ce-txt, .ce-done, .ce-nudge, .ce-seltime, .te-chip,
      .ly-btn, .ly-pp, .lpstep, .lpval, .lpdone, .pbtn, .eqhz, .mbtn, #volVal) { position: relative; }
    :where(.round, .chip, .pill, .seg button, .back, .shuffle-label, .swatches button, .ce-palette button, .grid button, .ce-txt, .ce-done, .ce-nudge, .ce-seltime, .te-chip,
      .ly-btn, .ly-pp, .lpstep, .lpval, .lpdone, .pbtn, .eqhz, .mbtn, #volVal, .switch)::after { content: ""; position: absolute;
      --y: min(0px, (100% - 44px) / 2); --x: min(0px, (100% - 44px) / 2);
      inset: max(-1 * var(--gt, var(--gy, 8px)), var(--y)) max(-1 * var(--gx, 4px), var(--x)) max(-1 * var(--gb, var(--gy, 8px)), var(--y)); }
    @supports (overflow: clip) { .pill.ghost { overflow: visible; overflow-x: clip; } }   /* (long names still end in …) */
    .back { --gx: 12px; } .seg { --gx: 0px; } .switch { --gx: 0px; } #volVal { --gy: 14px; }
    #mini .mbtn { --gx: 5px; --gy: 10px; } #mini .mbtn::after { top: -10px; bottom: -10px; } #miniBar { pointer-events: none; }   /* all of the mini player's height, so a near miss doesn't open the player */
    .searchbar input, .setsearch input, .xpsearch, #smSearch { min-height: 44px; }
    .searchbar { margin-bottom: 12px; } .frow { row-gap: 12px; } .le-tools { row-gap: 12px; }
    .grid button { min-height: 44px; }
    .swatches, .ce-palette { gap: 16px; --gx: 10px; --gy: 10px; }
    .swatches input[type=color] { width: 44px; height: 44px; padding: 7px; margin: -7px; }
    .swatches input[type=color].sel { box-shadow: none; background: radial-gradient(circle, transparent 17px, var(--text, #fff) 17.5px 19px, transparent 19.5px); }
    .smhead .round { --gx: 6px; }
    .eqcol .eqhz { width: 100%; --gx: 1px; --gt: 6px; --gb: 12px; } .advcol .eqhz { --gb: 18px; }
    .advcol .advbtns { gap: 16px; margin-top: 8px; } .advcol .pbtn { --gx: 5px; } #advEq .eq-foot { margin-bottom: 6px; }
    .song { padding-top: 12px; padding-bottom: 13px; } .song .more { margin-top: -12px; margin-bottom: -13px; } .song .loose::after { inset: -15px -5px -16px -23px; }
    #npArt { font-size: min(120px, 14vh); }
    @media (max-width: 340px) { #np:not(.sess) .chiprow .chip { padding-left: 8px; padding-right: 8px; } }   /* two rows of buttons instead of four */
    #np > * { flex-shrink: 0; }   /* too little height: the picture gets smaller, the sliders don't get squashed */
    #np:not(.sess) #npArt { width: min(100%, 360px, 42vh, 100vh - 458px - (var(--edges))); }
    #np { --edges: env(safe-area-inset-top, 0px) + env(safe-area-inset-bottom, 0px); }
    #np.sess #npArt { width: min(100%, 360px, 42vh, 100vh - 462px - (var(--edges))); }
    #np.sess.haslyr #npLyr { height: min(100vw - 48px, 360px, 42vh, 100vh - 462px - (var(--edges))); }
    .times, .ly-times, .volicon { pointer-events: none; }   /* (the text under a slider doesn't get in the way of it) */
    #np .chiprow { row-gap: 16px; } #np .chiprow .chip { margin-top: 0 !important; margin-bottom: 0 !important; } #np .chiprow + .chiprow { margin-top: 14px !important; }
    .setting select, #admin select, .xsrc select, .xprow select, .numbox { border: 4.5px solid transparent; background-clip: padding-box; margin: -4.5px; border-radius: 12.5px; }
    .numbox { width: 93px; }
    /* Sliders: the knob can be grabbed from 15 px around it. The slider is that much wider on both sides, and the line is drawn that much shorter: it looks the same */
    #seek, #vol, #lySeek, #advSeek, #lpRange, .setting input[type=range] { --k: 15px; --r: 7px; height: 44px; width: calc(100% + 2 * var(--k)); margin: 8px calc(-1 * var(--k)) -10px; }
    .setting input[type=range] { --k: 7px; }   /* (a bit less: these are in lists you scroll) */
    .lprow button::after { top: -7px; bottom: -1px; } #lpRange { --k: 10px; --r: 12px; margin-top: 1px; margin-bottom: -5px; } #seek { margin-top: 18px; }
    .volrow #vol { flex: 1 1 0; width: auto; min-width: 0; margin-top: -10px; margin-bottom: -10px; } #lySeek { margin-top: -11px; margin-bottom: -11px; }
    :is(#seek, #vol, #lySeek, #advSeek, #lpRange, .setting input[type=range])::-webkit-slider-runnable-track { background-size: calc(100% - 2 * var(--k)) 100%; background-position: center; background-repeat: no-repeat; border-radius: 0; }
    :is(#seek, #vol, #lySeek, #advSeek, #lpRange, .setting input[type=range])::-webkit-slider-thumb { width: calc(2 * (var(--r) + var(--k))); height: 44px; margin-top: -20px; border-radius: 0; background: radial-gradient(circle, var(--text) calc(var(--r) - .4px), transparent calc(var(--r) + .4px)); }
  }
</style>""")
R("const APP_VERSION = '2026.12.31.3'", "const APP_VERSION = '2027.1.1.1'"); R("const APP_NAME = '1.26.1.15 BETA'", "const APP_NAME = '1.26.1.16 BETA'")
_n17 = {"v": "1.26.1.16 BETA", "name": "Easier to hit", "items": [
 {"t": "Buttons are easier to hit.", "d": "The area you can tap is bigger around small buttons. The buttons themselves look the same, and no button takes its neighbour's taps."},
 {"t": "Song slider and volume.", "d": "You can grab them from around the knob."},
 {"t": "Fixed: the song slider could be very hard to hit.", "d": "On many iPhones the song slider was squashed to a few pixels high, because Now Playing didn't quite fit. Now the picture gets a little smaller instead."},
 {"t": "Mini player.", "d": "A tap just above or below its buttons no longer opens the big player."},
 {"t": "Song lists and colours.", "d": "The rows are slightly taller, and the colours are a little further apart."}]}
R("]; patchNotes = () => all;", ", " + _j.dumps(_n17, ensure_ascii=False) + "]; patchNotes = () => all;")

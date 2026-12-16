# Timeline and audio direction

Updated 2026-12-16 for the supplied Bengali narration.

## Picture

Every scene runs its registered animation for its full duration. A thin progress rail connects the narrative. There are no source, reference or quotation overlays in the rendered picture. Spoken captions remain optional.

Reference search selects at most one licensed image for the entire video, attached to a relevant middle scene. It appears briefly as a contained inset beside the animated explanation. Its position and scale stay fixed; only entrance and exit opacity change. Attribution, license and research records remain downloadable outside the picture. An illustrative diagram does not independently prove a narration claim.

## Sound

The original recording is preserved. The podcast preset applies local RNNoise cleanup, low-cut, restrained corrective EQ, de-essing, leveling and compression, followed by measured loudness normalization. A level-matched untreated reference is provided for comparison. Processing cannot reconstruct missing or clipped speech. The natural preset and individual controls remain available.

An original synthesized instrumental score supports the narration. Speech controls music ducking; separate animation entrance and node-reveal effects are also ducked. The short closing sound stays within the narration's duration. Original, reference, enhanced voice, music, effects and final mix are available separately. Heavy stages run sequentially.

## Research consulted

- [Blackmagic Design official training](https://www.blackmagicdesign.com/products/davinciresolve/training): the published editing, Introduction to Audio, Sound Design and Mixing lesson descriptions cover narrative editing, dialogue repair, spotting effects, EQ, dynamics, automation and delivery. These inform the layered workflow; this does not claim the complete hour-long training videos were watched.
- [Adobe Premiere automatic ducking guide](https://helpx.adobe.com/premiere/desktop/add-audio-effects/adjust-volume-and-levels/automatically-duck-audio.html): music attenuation under dialogue informs the local sidechain implementation.
- [Carla Gutierrez on editing FRIDA](https://blog.adobe.com/en/publish/2024/01/19/behind-scenes-of-frida-using-adobe-creative-cloud-frameio-with-carla-gutierrez): the published interview describes organizing archival sources and integrating animation, voice, music and review cuts. The corresponding direction here is narration-led structure with contextual archival material, rather than an image sequence selected without narrative context.
- [Dicky Everton BFE on documentary finishing](https://www.envypost.co.uk/how-online-editing-shapes-the-documentary-viewing-experience/): picture, graphics and sound should support the same narrative flow; archive retains its original aspect ratio. The inset uses `contain` rather than cropping or stretching reference imagery.
- [Newsshooter's Wabi-Sabi editing interview](https://www.newsshooter.com/2019/12/04/backpack-editing-for-a-feature-documentary/): key sound cues are placed with the picture edit before the sound design is filled out. This supports anchoring effects to scene and node events, with separate buses for later balancing.
- [Documentary editing tutorial listing](https://www.youtube.com/watch?v=bzF2ldIa8Js): discovered during research; direct playback was unavailable, so no analysis of its actual frames is claimed.

These are workflow references, not copied templates, footage or music. The implementation uses local Remotion and FFmpeg, without a paid enhancement service. Competitive quality and subjective vocal quality require human review; technical export checks alone do not establish either.

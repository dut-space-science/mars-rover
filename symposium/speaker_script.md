# Symposium Speaker Script (10 minutes)

**Speaker 1:** intro, slides 1 to 3 (about 1:20)
**Speaker 2:** everything else, slides 4 to 17 (about 8:40)
**Pace:** about 130 words a minute. Slides 5 and 7 are optional and get one line each. The next phase (slides 10 to 17) gets about 5 minutes, above the 4-minute minimum.

Stage directions are in *italics*. Nothing here is claimed beyond what the slides and notes already say.

---

## SPEAKER 1

### Slide 1: Title (0:15)
Good morning, everyone. We are the Exploratory Rover Team from the Durban University of Technology, and we are glad to be here at the fifth annual Space Science and CNS Symposium.

Over the next ten minutes we will show you what we have built, what we learnt, and where we want to take it next.

### Slide 2: The dream (0:40)
It starts with a dream. We want to explore the Moon, Mars and the unknown. We want to go where humans cannot yet go.

There is an old saying that curiosity killed the cat. We prefer the second half: satisfaction brought it back, with nine lives. Every rebuild and every failed test on this project has cost us one of those lives.

We have started this journey. This is where we are.

### Slide 3: We know ourselves (0:25)
So why did we enter Cars4Mars? Because we know ourselves. Students drift. We chase perfection, our scope creeps, and our deadlines slip.

So we built structure around our weaknesses. We borrowed a deadline from someone else. The competition gave us fixed deadlines, a fixed scope, exposure, and a working MVP.

*Hand over.* My colleague will take you through the competition and the rover.

---

## SPEAKER 2

### Slide 4: Competition criteria (0:35)
Cars4Mars is the African Rover Challenge, and it has two stages. The Launch stage was online: a strategy report, a final design report, a demonstration video and a presentation. Those reports forced real planning and scope control.

The Mars stage was in person at SANSA Hartebeesthoek on 19 September. Mission 1 was traversal: driving the rover remotely over a Mars-like course. Mission 2 was AI and autonomy: detect objects and navigate on its own.

Look at those tasks. Driving remotely, detecting objects and navigating alone are exactly what any exploration rover must do. They are also what a mine needs.

### Slide 5: Team (0:10) *optional*
It took a multidisciplinary team: mechanical, power and electronics, software and AI, and documentation. Each discipline owns part of the machine and part of the story.

### Slide 6: Here it is (0:45)
And here it is. One: six wheels with independent drive, on a rocker-bogie inspired suspension. Two: wireless control from up to 80 metres, with a live camera. Three: AI object detection for a hammer, a tennis ball and a traffic cone. Four: an onboard container for carrying objects.

The point for you is the second one. The operator stays at a distance from the hazard.

### Slide 7: Built by us (0:10) *optional*
All of it was designed, built and repaired by us, in-house. It is modular, so when something breaks we can fix it.

### Slide 8: What we demonstrated (0:35)
This is what we took to Hartebeesthoek. A web control app to drive the rover wirelessly, with a live camera feed up to 80 metres. For the AI mission, detection of the hammer, the tennis ball and the cone, plus colour detection on the live stream.

*Optional, one plain sentence on which tasks were and were not completed, and why. Only if the team agrees it.*

We went from a working prototype toward a reliable rover. That is Phase 1.

### Slide 9: What we learnt (0:45)
We learnt that a promising design must be backed by reliable execution. Three lessons.

Reliability: our services now restart on their own and a WiFi watchdog keeps the link up, so one fault does not end a run.

Integration and testing: our control app only broke on a real phone, and the software and firmware had to agree a written serial protocol.

Scope: we dropped the joystick for simple drive buttons, and trimmed detection settings so we could ship on time.

Which brings us to what is next.

### Slide 10: Different planet, same problem (0:35)
A Mars rover has to explore terrain nobody has mapped. It is driven from far away. It has to spot things on its own.

A mine has the same three problems: tunnels and pit walls that are unsurveyed, hazards a person should not stand next to, and areas that are slow or unsafe to reach.

We want to be straight with you. We are a student prototype with potential for inspection and surveying. We are not a proven mining solution. That is exactly why Phase 1 is about reliability and testing.

### Slide 11: Where people should not have to go (0:35)
*Ask the room:* how much of your inspection work still needs a person in a hazardous space?

Tunnels and stopes that need inspection. Pit walls and stockpiles to survey. Ground that is unstable or unsafe to enter.

In 2024, 42 people lost their lives on South African mines. That is the lowest on record, and it is still 42. We are not saying a rover would have changed that. We are saying this is where people should not have to go.

### Slide 12: Rover 2.0 video (0:50 of talking, plus the video)
*Press play. Say nothing for the first 10 seconds. Then talk over it. Stop the video when you have made your points.*

This is Rover 2.0. Six sprung wheels for rough ground. A sampling arm with containers on deck. A sensor mast with cameras and a dish antenna. Deployable solar panels for longer missions.

Several of these decisions come straight from the lessons we just told you about. *Pick two or three the team agrees on.*

To be clear: this is designed, not yet built.

### Slide 13: Three phases (0:45)
Here is how we get there, in three phases, each earning the next.

Phase 1: build and validate. Build Rover 2.0 in stages, with reliable drive and power, stronger remote control, better AI and navigation, and realistic field testing.

Phase 2: remote inspection and surveying, with mapping and sensing, and extended missions.

Phase 3: sampling, with sampling tools and a composition sensor.

Each phase ends with a field test before the next begins. Phase 1 is a low-risk, clearly measurable step.

### Slide 14: The path from here (0:25)
The same rugged mobility, autonomy, remote operation and sensing serves two worlds: exploration in space, and remote inspection and surveying on Earth.

We will keep the claim small. Pilot data will validate the next claims. And we will keep the deadline discipline we learnt on slide 3.

### Slide 15: What support builds first (0:45)
So what do we need first? Not cash. Working tools, space and materials.

Working tools: soldering, measuring and hand tools. A lab and workshop space: a bench, storage and a charging area. 3D printing: a printer and filament for parts and spares. Compute and sensors: cameras, boards and sensors for Rover 2.0. And a test ground: rough terrain to drive and detect on.

### Slide 16: Research that grows (0:35)
This work is also research, and students are already working on parts of it. A robotic arm for Phase 3 sampling. Map navigation for Phase 2. Smart energy management for longer missions on solar and battery. A local server, Sovren, so data stays on our own network. And RF communication, a stronger control link than today's 80 metres, with our lecturers' expertise.

If you work in any of these areas, please come and talk to us.

### Slide 17: Close (0:20)
Let us build South Africa's next rover, and the tools for safer exploration, together.

*Pause.*

You can reach us at the DUT Space Science and CNS Research Centre. Thank you. We would be glad to take your questions.

### Slide 18: Thank You
*Leave on screen during questions.*

---

## Before you present
- **Timing:** read it aloud once with a stopwatch. If you run over, cut slides 5 and 7 first, then shorten slide 14.
- **Slide 8:** decide together whether to state which tasks were completed. Do not call it a victory and do not apologise.
- **Slide 12:** agree which two or three design decisions you will link to competition lessons.
- **Slide 17:** confirm the contact email before you present (the deck's address was read from a cut-off banner). If you want, read it out.
- **Slide 11:** confirm the mining examples with a mining contact.

# The Eternal Afternoon: everything that is said and done in it. Tools/quest/story.py turns this into numbers and slips of paper.
#
#   == name                 a scene. The game starts scenes from spots (places.json) or from other scenes
#   M: W: F: N:             Morrow, the witch, one of his friends, or nobody (a remark) says something. The player goes on with E
#   M~ F~ N~                said in passing: nobody has to press anything
#   ?                       a question to the player. One line for each answer:  * words [Name lo hi] -> scene
#   set / add / glide / if / go / run / wait / until / sound / move / sit / stand / act / camera / save / page / end
#
# Numbers: Quest 0 not met, 1 met, 2 he knows about sunsets, 3 helping, 4 everything found, 5 the machine is whole, 6 sunset,
# 7 afterwards, 8 the page is drawn, 9 been home. Prism, Weight, Guest: 0 not yet, 1 begun, 2 found, 3 in the machine.

# ================================================================ 1. The stranger

== arrive
wait 3
N~ It got quiet. The shadows have stopped where they are.
wait 5
N~ Something is standing between the trees. It was not there when I looked before.
end

== first_chair
N~ A chair, facing nothing much. The seat is worn through.
end

== first_sign
N~ An arrow, painted by hand. Then painted over. Then painted again.
end

== meet
hold
face morrow
wait 0.6
M: Oh. You're new.
set MetMorrow 1
save
W: What are you doing?
M: Waiting for that rock to move.
W: How long have you been waiting?
M: About forty thousand years.
wait 1.4
M: Starting to think it's dead.
M: Morrow, by the way. That's me. The rock never said.
set Quest 1
save
go questions

== questions
?
* Where am I?  [AskWhere 0 0] -> q_where
* Who are the ones watching me?  [AskWho 0 0] -> q_who
* Forty thousand years?  [AskOld 0 0] -> q_old
* What is all this?  [AskThings 0 0] -> q_things
* Have you ever tried to leave?  [AskLeave 0 0] -> q_leave
* Why doesn't the sun move?  [AskSun 0 0] -> q_sun
* I'll look around a bit. -> q_later

== q_where
set AskWhere 1
M: The afternoon.
W: Which afternoon?
M: Just the one. We never needed a second.
M: Somebody named it once. The Eternal Afternoon. There was a committee. It took nine hundred years and there was no cake.
go questions

== q_who
set AskWho 1
M: The neighbors.
M: You're the first new thing they've seen since the hills. They were not sure about the hills either.
W: They disappear when I walk up to them.
M: They're shy. You go long enough without a hello and you forget which end of it you hold.
go questions

== q_old
set AskOld 1
M: Give or take. I looked away once. Sneeze.
W: So you can't die?
M: Nobody here can. It just never came up.
M: People say it must be wonderful. And it was. For the first four or five.
W: Years?
M: Million.
go questions

== q_things
set AskThings 1
M: Hobbies.
M: That one butters bread. That one unbutters it. I was very happy with those two for a while.
W: And that one?
M: It hums when you're sad.
wait 1.5
M: It's broken.
wait 1
M: It just hums.
go questions

== q_leave
set AskLeave 1
M: Sure. Tuesday.
W: This Tuesday?
M: There was only the one.
M: I walked until I got back here. Took a while. My chair was still warm, though. That's the sun for you.
go questions

== q_sun
set AskSun 1
M: Move where?
W: Down. In the evening. Where I'm from it goes down.
wait 1.2
M: Down.
W: It sets. The sky goes orange and then it's night.
glide MGaze 1 over 1.2
wait 2.2
M: Say that again. The orange part.
set Quest 2
save
go sunset_talk

== q_later
if Quest 2 9 -> later_known
M: Take your time. Everybody does.
end
== later_known
M: I'll be up on the hill. Take your time. I have some.
end

== again_early
hold
face morrow
M: Still nothing. It leaned a little. That may have been me.
go questions

# ================================================================ 2. The invention

== sunset_talk
W: It turns orange, along the edge. Then pink above that. Then it goes.
M: And you just let it?
W: There's another one the next day.
wait 1.8
glide MGaze 0 over 1
M: Huh.
M: I've been building one of those.
W: A sunset?
M: I didn't know it had a name. I only had a drawing. Come on. It's up the hill.
set Quest 3
save
run morrow_to_hill
wait 1.6
end

== morrow_to_hill
glide MorrowUp 0 over 1.1
wait 1.3
move Morrow m_hill
set MSit 0
set MMug 0
set MGaze 0
wait 0.4
glide MorrowUp 1 over 1.1
end

== hill
hold
face morrow
M: You walked. That's nice. Nobody walks anymore.
W: What is it?
M: The Tomorrow Machine.
M: You pull that, those turn, the mirrors take the sun by the ear, and it goes down. In principle.
W: Did it ever work?
M: It made toast once. We don't talk about that.
W: What's missing?
M: The prism. The counterweight. And an audience.
M: The prism is in the crystal field, west of my chair. The counterweight is inside something I'm not proud of, east of here.
W: And the audience?
wait 1.4
M: Let's do the easy ones first.
set HillTold 1
set Quest 3
save
?
* I'll help. -> hill_yes
* What happens if it works? -> hill_what
* Why do you want a sunset? -> hill_why

== hill_yes
M: Great. No rush. That's more or less the whole problem with the place.
run help_out
end
== hill_what
M: Then something will have happened.
wait 1
M: You have no idea how that sounds, do you.
go hill_yes
== hill_why
M: I've seen everything else.
wait 1.2
M: That's not all of it. Ask me later.
go hill_yes

== help_out
wait 4
N~ West, east, and everywhere. All right.
end

== hill_again
hold
face morrow
M: West is the crystals. East is the contraption. And the neighbors are more or less everywhere, if you hold still.
end
== ready_hint
M~ That's all of it. Put them in. I'll hold the instructions the right way up.
end

# He never walks while somebody looks. He goes down in one place and comes up in another.
# ================================================================ 3a. The prism

== prism_find
hold
set MorrowUp 0
move Morrow m_prism
set MSit 0
set MMug 0
glide MorrowUp 1 over 1
face morrow
wait 1
set Prism 1
save
M: You found it. I took the stairs.
M: There's a prism in the big one. It only lets go if you give it what it wants.
W: What does it want?
M: Light. Same as anybody. Turn the mirrors until it gets some.
end
== come_prism
glide MorrowUp 0 over 0.9
wait 1
move Morrow m_prism
glide MorrowUp 1 over 1
end

== turn_a
add MirrorA 1
go turned
== turn_b
add MirrorB 1
go turned
== turn_c
add MirrorC 1
go turned
== turned
sound S_Scrape
add Turns 1
wait 0.5
if BeamAt 4 4 -> prism_free
if Turns 1 1 -> prism_talk_1
if Turns 3 3 -> prism_talk_2
if Turns 6 6 -> prism_talk_3
if Turns 9 9 -> prism_talk_4
if Turns 14 14 -> prism_help
end

== prism_talk_1
chat pt1
end
== pt1
M~ I had a friend who got everything she wanted. It took her a million years.
wait 4.4
M~ Then she wanted to want something.
end
== prism_talk_2
chat pt2
end
== pt2
M~ Do you think somebody could get bored of having all of it?
wait 4.2
W~ I got bored of a cake once. It was my birthday.
wait 3.6
M~ How far in?
wait 2.4
W~ Fourth slice.
end
== prism_talk_3
chat pt3
end
== pt3
M~ Fourth slice. That's about where we are.
end
== prism_talk_4
chat pt4
end
== pt4
M~ I don't think it was the cake's fault.
end
== prism_help
chat pt5
end
== pt5
M~ The first mirror wants to look at the second. The second wants to look at the third. It's a bit like a dance.
end

== prism_free
hold
face crystal
sound S_Chime
glide CrystalOpen 1 over 2.2
camera Crystal 1.6
wait 3.4
camera her 1.4
M: There she goes. She's been in there since before there was a there.
act pick_up
wait 0.7
sound S_Take
set Prism 2
save
W: It's heavy.
M: It's mostly yesterday.
go one_found

# ================================================================ 3b. The counterweight

== weight_find
hold
set MorrowUp 0
move Morrow m_weight
set MSit 0
set MMug 0
glide MorrowUp 1 over 1
face morrow
wait 1
set Weight 1
save
W: What does this one do?
M: Raises the platform.
W: And what does the platform do?
M: Gets raised.
wait 1
M: I didn't need it raised. I needed something to do on a Tuesday.
M: The counterweight is up on top. It comes down if both sides feel appreciated. The stones are all different. So are the sides.
end
== come_weight
glide MorrowUp 0 over 0.9
wait 1
move Morrow m_weight
glide MorrowUp 1 over 1
end

== stone_a
set CarryStone 1
set StoneA 3
go took
== stone_b
set CarryStone 2
set StoneB 3
go took
== stone_c
set CarryStone 3
set StoneC 3
go took
== took
act pick_up
sound S_Take
end

== put_left
if CarryStone 1 1 -> left_1
if CarryStone 2 2 -> left_2
if CarryStone 3 3 -> left_3
end
== left_1
set StoneA 1
go put
== left_2
set StoneB 1
go put
== left_3
set StoneC 1
go put
== put_right
if CarryStone 1 1 -> right_1
if CarryStone 2 2 -> right_2
if CarryStone 3 3 -> right_3
end
== right_1
set StoneA 2
go put
== right_2
set StoneB 2
go put
== right_3
set StoneC 2
go put
== put
set CarryStone 0
sound S_Stone
add Puts 1
if Puts 1 1 -> weight_talk_1
if Puts 3 3 -> weight_talk_2
if Puts 5 5 -> weight_talk_3
if Puts 8 8 -> weight_help
end
== clear_left
if StoneA 1 1 -> down_a
if StoneB 1 1 -> down_b
if StoneC 1 1 -> down_c
end
== clear_right
if StoneA 2 2 -> down_a
if StoneB 2 2 -> down_b
if StoneC 2 2 -> down_c
end
== down_a
set StoneA 3
set CarryStone 1
go took
== down_b
set StoneB 3
set CarryStone 2
go took
== down_c
set StoneC 3
set CarryStone 3
go took

== weight_talk_1
chat wt1
end
== wt1
M~ I used to have a perfectly good door. I bricked it up so I'd have to find another way in.
wait 4.6
W~ Did you?
wait 2
M~ Window. Very satisfying. Then I bricked that up.
end
== weight_talk_2
chat wt2
end
== wt2
M~ If nothing is wrong you have to make something wrong. Otherwise what would you fix?
wait 4.8
W~ My sink has been dripping since spring.
wait 3
M~ You are living the dream.
end
== weight_talk_3
chat wt3
end
== wt3
M~ A fellow over the ridge invented a knot so he could spend his life untying it. Happiest person I knew.
wait 5
M~ Somebody handed him scissors.
end
== weight_help
chat wt4
end
== wt4
M~ The big stone is worth the other two together. I counted. I had time.
end

== lever
hold
act operate
wait 0.3
sound S_Lever
glide Lever 1 over 0.4
wait 0.8
if Balance 0 0 -> lever_right
go lever_wrong

== lever_wrong
sound S_Gears
glide OddShake 1 over 0.6
wait 1.6
if Fails 0 0 -> fail_first
glide OddShake 0 over 0.4
sound S_Clank
glide Lever 0 over 0.5
add Fails 1
M: Not quite. One side is sulking.
end

== fail_first
set Fails 1
save
sound S_Boing
glide Bread 1 over 1.1
glide OddShake 0 over 0.3
wait 2
W: Was that bread?
M: Nobody was hurt.
wait 1.2
M: It's very old bread.
glide Lever 0 over 0.5
set Bread 2
end

== lever_right
sound S_Gears
glide OddTurn 1 over 5
glide WeightDown 1 over 4.6
wait 4.8
sound S_Clank
wait 0.6
act pick_up
wait 0.7
sound S_Take
set Weight 2
save
M: Look at that. It does something.
W: You sound disappointed.
M: Well. Now it's finished.
go one_found

# ================================================================ 3c. The audience

== guests_ask
hold
face morrow
M: So. The audience.
W: Who's coming?
wait 1.6
M: I built it so they'd have a reason to. My friends. We used to sit on this hill.
W: What happened?
M: Nothing happened. I was going to call. They were going to call.
W: How long ago was that?
M: Two million years, about.
wait 1.4
M: It gets harder to open with.
M: I made an invitation. You take it. They might not see me coming and leave.
sound S_Paper
act pick_up
set Guest 1
save
M: One of them sits by the water, south of my chair. Don't run at them. I ran at them once.
end

== friend_first
N~ There. By the water. If I run it will be gone.
end
== friend_gone
N~ Gone. Chasing only makes them go.
end
== friend_gone_2
N~ Maybe if I sit down. And look at the water instead.
end

== friend_sit
hold
sit bench_friend
sound S_Creak
wait 2
set Sitting 1
N~ Two can sit here.
until FriendNear 0.97 60
wait 1.6
F: ...
W: Hello.
F: ...
F: You're sitting.
W: So are you.
wait 1.8
F: Did somebody send you?
?
* Morrow made something. He'd like you to see it. -> friend_true
* He misses you. -> friend_misses
* (put the invitation down between you) -> friend_put

== friend_true
F: He's always making something.
wait 1.6
F: Did he ask about me?
W: He wrote it down.
go friend_put
== friend_misses
wait 2
F: He never said.
W: Neither did you.
wait 1.5
F: No.
go friend_put
== friend_put
sound S_Paper
set Invite 1
wait 1
N: "Hill. Whenever. Bring a chair. M."
wait 2.4
sound S_Paper
set Invite 0
wait 1.4
F: I thought he was angry.
W: He thought you were busy.
wait 2
F: Two million years.
wait 1.6
F: I'll bring a chair.
set Guest 3
save
set FriendLeaves 1
wait 1.6
stand
set Sitting 0
go one_found

== one_found
if Found 3 3 -> all_found
if Found 2 2 -> two_found
run after_one
end
== after_one
wait 3
if Prism 2 3 -> hint_east
M~ Crystals next. West of my chair. You can't miss them. I've tried.
end
== hint_east
M~ The other thing is east of the hill. It's the big pointless one.
end
== two_found
run hint_hill
end
== hint_hill
wait 2
M~ That's the easy ones. Come up the hill when you have a minute.
wait 3
glide MorrowUp 0 over 1
wait 1.1
move Morrow m_hill
glide MorrowUp 1 over 1
end
== all_found
set Quest 4
save
run to_hill_again
end
== to_hill_again
N~ That's everything. Up the hill, then.
end

# ================================================================ 4. The first sunset

== put_prism
hold
act operate
wait 0.6
sound S_Clank
set Prism 3
save
W: Is this the right way up?
M: It's a prism. It's all up.
go machine_check
== put_weight
hold
act operate
wait 0.6
sound S_Clank
set Weight 3
save
M: That's what it was missing. Something to pull against.
go machine_check
== machine_check
if Whole 1 1 -> machine_whole
end
== machine_whole
set Quest 5
save
M: That's all of it. I want to look at it for a minute before we find out.
end
== whole_again
hold
face morrow
M: Let me have this. Nothing's gone wrong yet.
end

== machine_start
hold
camera Machine 2.2
glide MLever 1 over 0.8
sound S_Lever
wait 1.4
sound S_Gears
glide GearSpeed 0.6 over 3
wait 2.6
glide MachineShake 1 over 1.2
glide MirrorsUp 1 over 5
sound S_Rattle
wait 3.6
glide BeamUp 1 over 1.4
sound S_Chime
wait 2
sound S_Break
glide BeamUp 0 over 0.3
glide GearSpeed 0 over 0.5
glide MachineShake 0 over 0.3
glide Loose 1 over 0.9
wait 2.2
M: Hm.
glide MorrowUp 0 over 0.6
wait 0.7
move Morrow m_machine
glide MorrowUp 1 over 0.7
wait 1.1
glide MStrike 1 over 0.5
wait 0.45
sound S_Whack
glide MStrike 0 over 0.6
wait 1.1
glide GearSpeed 1 over 3.2
glide BeamUp 1 over 2
sound S_Gears
wait 1.8
M: There.
set Quest 6
set Evening 0.001
glide Evening 1 over 54
glide MachineShake 0.25 over 4
camera her 3
save
run gathering
end

== gathering
glide Gather 1 over 36
wait 3
glide MorrowUp 0 over 0.9
wait 1
move Morrow m_seat
set MSit 1
set MGaze 1
glide MorrowUp 1 over 1.4
wait 5
set SeatFree 1
wait 14
glide OldFriend 1 over 5
wait 6
F~ Been a while.
wait 2.6
M~ Yeah.
wait 2.8
F~ How've you been?
wait 3
M~ Pretty much the same.
wait 5
set Greeted 1
until EveningSeat 1 24
if EveningSeat 0 0 -> nudge
end
== nudge
M~ There's a chair here. If you like chairs.
until EveningSeat 1 45
if EveningSeat 0 0 -> alone
end
== alone
set SeatFree 0
go ending

== sit_with_him
hold
set SeatFree 0
sit bench_hill
sound S_Creak
set EveningSeat 1
until Greeted 1 60
glide MGaze 0.7 over 2
wait 6
M: So how often does this happen where you're from?
W: Every day.
wait 1.6
M: Every day?
W: Yeah.
wait 2.4
M: You must spend a lot of time watching them.
wait 5
?
* I used to. -> said_used
* Honestly, I barely notice them. -> said_barely
* Sometimes. -> said_sometimes
* (say nothing) -> said_nothing

== said_used
set Said 1
wait 1.2
M: What got in the way?
W: I don't know. Dinner.
wait 2
M: Must have been some dinner.
go last_light
== said_barely
set Said 2
wait 2.4
M: That's all right.
wait 2.6
M: I had a rock I barely noticed for the first ten thousand years.
go last_light
== said_sometimes
set Said 3
wait 1.4
M: Sometimes is a lot. If it's every day.
go last_light
== said_nothing
set Said 4
wait 5
M: Yeah.
go last_light

== last_light
save
wait 9
F~ It's going behind the hill.
wait 3
M~ It does that.
wait 8
run ending
until Ended 1 90
M: Well. That was nice.
wait 2
W: Can you fix it?
M: Probably.
wait 2.4
M: Sit a minute, though.
wait 5
set Quest 7
save
go borrow

# It comes down whether she sits there or not. Then the afternoon is back, as if nothing had been.
== ending
sound S_Rattle
glide MachineShake 1 over 1.5
wait 2.2
sound S_Break
glide Loose 2 over 1.4
glide GearSpeed 0 over 2.4
glide BeamUp 0 over 1.6
wait 1.4
sound S_Clank
glide Fallen 1 over 1.8
glide MachineShake 0 over 1
wait 1.6
sound S_Stone
wait 0.8
glide Evening 0 over 26
wait 20
set Ended 1
if EveningSeat 0 0 -> nice_alone
end
== nice_alone
M~ Well. That was nice.
wait 4
F~ It fell over.
wait 2.4
M~ It did that too.
set Quest 7
save
wait 5
M~ Is that a book you've got there?
end

== after_evening
hold
face morrow
M: I keep thinking it's going to come back.
W: It does. Where I'm from.
M: You said. I believe you. I just like saying it.
end

# ================================================================ 5. His page

== borrow_standing
hold
face morrow
go borrow
== borrow
if HasBook 0 0 -> no_book
M: Is that a book?
W: It's where I put things. So I don't lose them.
M: Can I borrow it?
act hand_over
wait 1.8
sound S_Paper
set Lent 1
go he_draws
== no_book
M: You look like somebody who keeps things in a book.
W: It's on my desk. At home.
M: I'll use the back of the instructions, then. You can glue it in.
sound S_Paper
go he_draws
== he_draws
glide MBook 1 over 0.8
wait 1.6
sound S_Pencil
glide MWrite 1 over 0.8
wait 6
sound S_Pencil
wait 5
glide MGaze 1 over 1
glide MWrite 0 over 0.6
wait 5.5
M: How do you spell "every"?
W: The way it sounds.
wait 1.2
glide MGaze 0 over 1
glide MWrite 1 over 0.6
sound S_Pencil
wait 6
glide MWrite 0 over 0.8
wait 1.5
M: There. Don't look at it until I'm not looking.
glide MBook 0 over 0.6
set Lent 0
act take_back
sound S_Paper
set Quest 8
save
wait 1.6
M: Oh. This was left over.
sound S_Take
wait 0.8
W: It's tiny.
M: It's the first one. I started small.
stand
run way_home
end

== way_home
wait 6
M~ If you want to get back, it grows where you came in. Same one. You just eat the other side.
end

# ================================================================ 6. Going home

== go_home
hold
N: The same mushroom. Or its other end.
?
* Eat the other side. -> homeward
* Not yet. -> stay
== stay
end
== homeward
act pick_up
sound S_Bite
wait 0.6
if Quest 8 8 -> homeward_evening
set Homeward 1
end
== homeward_evening
set HomeEvening 1
set Quest 9
save
set Homeward 1
end

== home_seat
rest porch_step
end

== keepsake
wait 0.8
M~ Still works. Mostly.
wait 60
end

# ================================================================ 7. Coming back

== rock_again
hold
face morrow
if BackTold 0 0 -> rock_first_time
go back_questions
== rock_first_time
set BackTold 1
save
M: Oh. You're not new.
W: Still waiting for the rock?
M: We thought we'd give it another chance.
F: It moved.
M: It did not move.
F: I felt something.
go back_questions
== back_questions
?
* Did you fix the machine?  [BackFix 0 0] -> b_fix
* What do you all talk about?  [BackTalk 0 0] -> b_talk
* I watched one. At home.  [BackSaw 0 0] -> b_saw
* Do you want to see one again?  [BackMore 0 0] -> b_more
* About what I said, that evening.  [BackSaid 0 0] -> b_said
* I just came by. -> b_bye

== b_fix
set BackFix 1
M: I had a look at it.
wait 1.2
M: Then somebody came by, so I put the wrench down.
W: And?
M: Can't find the wrench. Haven't looked.
go back_questions
== b_talk
set BackTalk 1
M: Nothing, mostly. We're about four thousand years behind on nothing.
F: He told us about the toast.
M: I did not tell them about the toast.
go back_questions
== b_saw
set BackSaw 1
wait 1
M: How was it?
W: Orange. Then pink.
M: Then it went?
W: Then it went.
wait 1.6
M: Good.
go back_questions
== b_more
set BackMore 1
wait 1.6
M: Sure.
wait 1.4
M: If there's one going, I'd come. I wouldn't build it, though.
go back_questions
== b_said
set BackSaid 1
if Said 1 1 -> bs_used
if Said 2 2 -> bs_barely
if Said 3 3 -> bs_sometimes
M: You didn't say anything.
wait 1
M: I remember it well. It was one of the better things anybody's said.
go back_questions
== bs_used
M: You used to watch them. I thought about that. How was dinner?
W: Burnt. I was looking out of the window.
M: Ha.
go back_questions
== bs_barely
M: You barely notice them. I told the others. They want to know what you do notice.
W: The drip in my sink.
M: They loved that.
go back_questions
== bs_sometimes
M: Sometimes, you said. We use that one now. How are you? Sometimes.
go back_questions
== b_bye
M: That's a good reason.
end

== back_sit
rest bench_rock
wait 5
N~ The rock does not move.
wait 6
F~ There.
wait 2.4
M~ That was the wind.
wait 3
F~ We don't have wind.
end

== friend_rock
hold
face friend
if FriendBack 0 0 -> fr1
if FriendBack 1 1 -> fr2
F: He snores, you know. With his eyes open.
end
== fr1
set FriendBack 1
F: I brought the chair.
W: I see that.
F: I had it ready. The whole time.
end
== fr2
set FriendBack 2
F: You can sit closer than you think. With most of us.
end

== wreck
N~ It came down all at once, and nobody has picked it up. There are cups on it now.
end

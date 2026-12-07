# Lesson 08: saving and exporting
#
# A scene and its whole timeline fit in one file. Here we save the transport
# from lesson 04, load it back without rebuilding anything, and export a still
# image of it at any moment.
#
# Run it with:  python examples/08_saving_and_exporting/main.py
#
# The files are written to the current directory.

from atomdance import Document, Scene, Sequence

# The scene from lesson 04: one tweezer carries an atom 8 µm to the right.
scene = Scene()
scene.add_atom(scene.add_trap(0.0, 0.0))
scene.add_trap(8.0, 0.0)
tw = scene.add_tweezer(0.0, 0.0)
scene.fit_to_content(padding=2.0)

seq = Sequence(max_velocity=4.0)
seq.pickup(tw)
seq.move(tw, 8.0, 0.0)
seq.release(tw)
seq.move(tw, -8.0, 0.0)

# append() compiles the sequence into the scene's timeline without opening a
# window. Only the timeline is saved, not the Sequence that produced it.
scene.append(seq)

# The quickest way to save. The extension picks the format: .adm is compact
# binary, .adm.json is the same content as readable JSON.
scene.save("transport.adm")

# A Document is what a file holds: the scene's starting frame, its timeline,
# and a few metadata fields. AtomDance never reads the metadata itself; it is
# there for you and for the tools that open the file.
doc = scene.to_document()
doc.title = "Single-atom transport"
doc.author = "AtomDance lessons"
doc.length_unit = "µm"
doc.save("transport.adm.json")

# Loading needs none of the code above. Document.load gives you the metadata;
# Scene.load goes straight to a scene, ready to play.
print(Document.load("transport.adm.json").title)
replay = Scene.load("transport.adm.json")
print(f"the loaded timeline lasts {replay.timeline_duration:.2f} s")

# seek(t) shows the scene as it is at time t, so any moment can be exported.
# At t = 1.5 s the atom is halfway across. save_png renders on the GPU;
# save_svg writes vector graphics and needs no GPU.
replay.seek(1.5)
replay.save_png("transport.png", width=800, height=400)
replay.save_svg("transport.svg", width=800, height=400)

# Rewind and play the loaded copy.
replay.seek(0.0)
replay.show().wait()

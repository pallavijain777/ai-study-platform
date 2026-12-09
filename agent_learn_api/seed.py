"""The ready-made Cell Biology course every guest and new account gets. Needs no AI calls."""
import random
from datetime import timedelta

from agent_learn_api import db
from agent_learn_api.models import Chunk, Deck, Document, MindMap, Note, Question, Quiz, Workspace, utcnow

S, P, R, D, G = "Cell structure", "Photosynthesis", "Cellular respiration", "Cell division", "Genetics"

# topic, difficulty, question, correct answer, wrong answers, explanation
QUIZZES = [
    ("Starter check", 9, "10001", [
        (S, "easy", "Which part of the cell contains most of its DNA?", "Nucleus", ["Ribosome", "Cell membrane", "Vacuole"], "In plant and animal cells, the nucleus holds the chromosomes, which are made of DNA."),
        (P, "easy", "Which gas do plants take in for photosynthesis?", "Carbon dioxide", ["Oxygen", "Nitrogen", "Hydrogen"], "Plants combine carbon dioxide with water, using light energy, to make glucose."),
        (R, "easy", "What is the main purpose of cellular respiration?", "To release usable energy from glucose", ["To make glucose from light", "To remove water from cells", "To copy DNA"], "Respiration breaks down glucose and stores the released energy in ATP."),
        (D, "easy", "How many cells does one round of mitosis produce?", "2", ["1", "4", "8"], "Mitosis followed by cell division gives two genetically identical cells."),
        (G, "easy", "What is a gene?", "A section of DNA that carries instructions", ["A type of cell", "A kind of sugar", "The wall around a nucleus"], "A gene is a length of DNA, often coding for a protein."),
    ]),
    ("Cells and energy", 5, "11001", [
        (S, "easy", "Which structure controls what enters and leaves a cell?", "Cell membrane", ["Nucleus", "Chloroplast", "Ribosome"], "The membrane is partially permeable, so it lets some substances through and blocks others."),
        (P, "medium", "Where in a plant cell does photosynthesis happen?", "Chloroplasts", ["Mitochondria", "Nucleus", "Ribosomes"], "Chloroplasts contain chlorophyll, which absorbs light."),
        (R, "medium", "Which process happens without oxygen in hard-working muscles?", "Anaerobic respiration", ["Photosynthesis", "Aerobic respiration", "Osmosis"], "When oxygen runs short, muscles respire anaerobically and make lactic acid."),
        (D, "medium", "In which phase of mitosis do chromosomes line up in the middle of the cell?", "Metaphase", ["Prophase", "Anaphase", "Telophase"], "M for metaphase, M for middle."),
        (G, "easy", "What shape is a DNA molecule?", "Double helix", ["Single ring", "Flat sheet", "Solid sphere"], "Two strands of DNA twist around each other to form a double helix."),
    ]),
    ("Mixed review", 2, "11011", [
        (S, "medium", "Which structure is found in plant cells but not animal cells?", "Cell wall", ["Nucleus", "Mitochondrion", "Cell membrane"], "The cellulose cell wall supports plant cells. Animal cells don't have one."),
        (P, "medium", "Which of these is a product of photosynthesis?", "Glucose", ["Carbon dioxide", "Lactic acid", "Nitrogen"], "Photosynthesis makes glucose and releases oxygen."),
        (R, "medium", "Which molecule directly powers most work in a cell?", "ATP", ["DNA", "Starch", "Chlorophyll"], "ATP passes energy from respiration to the processes that need it."),
        (D, "medium", "Which type of cell division makes sperm and egg cells?", "Meiosis", ["Mitosis", "Binary fission", "Budding"], "Meiosis halves the chromosome number, so fertilisation restores the full number."),
        (G, "medium", "In DNA, which base pairs with adenine (A)?", "Thymine (T)", ["Guanine (G)", "Cytosine (C)", "Uracil (U)"], "In DNA, A pairs with T, and C pairs with G."),
    ]),
]

BANK = [
    (R, "easy", "Where does most aerobic respiration take place?", "Mitochondria", ["Chloroplasts", "Nucleus", "Cell wall"], "Mitochondria are where most ATP is made in aerobic respiration."),
    (R, "easy", "Which gas is used up in aerobic respiration?", "Oxygen", ["Carbon dioxide", "Nitrogen", "Helium"], "Aerobic means 'with oxygen'. Glucose reacts with oxygen to release energy."),
    (R, "easy", "Which two waste products does aerobic respiration make?", "Carbon dioxide and water", ["Oxygen and glucose", "Lactic acid and oxygen", "Starch and water"], "Glucose + oxygen gives carbon dioxide + water, and energy is released."),
    (R, "medium", "Why does anaerobic respiration release less energy than aerobic respiration?", "Glucose is only partly broken down", ["It uses more oxygen", "It only happens at night", "It needs chlorophyll"], "Without oxygen, much of the energy stays locked in lactic acid or ethanol."),
    (R, "medium", "What do yeast cells make when they respire without oxygen?", "Ethanol and carbon dioxide", ["Lactic acid and oxygen", "Glucose and water", "Starch and oxygen"], "This is fermentation. It makes bread rise and is used in brewing."),
    (D, "easy", "Compared with the parent cell, the cells made by mitosis are...", "Genetically identical", ["Half the chromosomes", "Completely different", "Without DNA"], "Mitosis copies the full set of chromosomes into each new cell."),
    (D, "easy", "Why do the body's cells divide by mitosis?", "For growth and repair", ["To make sperm and eggs", "To release energy", "To digest food"], "New identical cells replace damaged ones and allow growth."),
    (D, "medium", "How many chromosomes does a normal human body cell have?", "46", ["23", "44", "92"], "That is 23 pairs, with one of each pair from each parent."),
    (D, "medium", "What must happen to DNA before a cell divides?", "It is copied", ["It is destroyed", "It leaves the cell", "It turns into protein"], "Copying first means each new cell gets a complete set."),
    (P, "easy", "What does chlorophyll do?", "Absorbs light energy", ["Stores water", "Releases carbon dioxide", "Copies DNA"], "Chlorophyll is the green pigment that captures light."),
    (P, "medium", "Which of these could limit the rate of photosynthesis on a warm, cloudy day?", "Light intensity", ["Oxygen level", "Nitrogen level", "Wind direction"], "When light is low, photosynthesis slows down even if it is warm enough."),
    (P, "hard", "Very high temperatures slow photosynthesis mainly because...", "Enzymes lose their shape", ["Light becomes weaker", "Roots stop growing", "Carbon dioxide disappears"], "The enzymes that control photosynthesis are denatured by too much heat."),
    (S, "hard", "Which structure makes proteins?", "Ribosome", ["Vacuole", "Cell wall", "Nucleolus membrane"], "Ribosomes join amino acids together in the order the gene specifies."),
    (S, "hard", "Why do muscle cells contain many mitochondria?", "They need a lot of energy", ["They store water", "They make glucose", "They have no nucleus"], "More mitochondria means more ATP for contraction."),
    (G, "hard", "Two parents are both Bb. What is the chance that a child is bb?", "25%", ["0%", "50%", "75%"], "A Bb × Bb cross gives BB, Bb, Bb and bb, so one in four is bb."),
    (G, "hard", "An organism with two different alleles for a gene is called...", "Heterozygous", ["Homozygous", "Haploid", "Identical"], "Hetero means different. Homozygous means both alleles are the same."),
]

NOTES = """## Cell structure
All living things are made of cells. The **nucleus** holds DNA, the **cell membrane** controls what goes in and out, **mitochondria** release energy and **ribosomes** make proteins. Plant cells also have a **cell wall**, a large **vacuole** and, in green parts, **chloroplasts**.

## Photosynthesis
Plants make their own food using light.

- **Word equation:** carbon dioxide + water → glucose + oxygen
- **Where:** in chloroplasts, which contain chlorophyll
- **Limited by:** light, carbon dioxide and temperature

## Cellular respiration
Every living cell respires, all the time. Respiration releases energy from glucose and stores it in **ATP**.

- **Aerobic (with oxygen):** glucose + oxygen → carbon dioxide + water
- **Anaerobic in muscles:** glucose → lactic acid
- **Anaerobic in yeast:** glucose → ethanol + carbon dioxide

Aerobic respiration releases far more energy, because glucose is fully broken down.

## Cell division
- **Mitosis** makes 2 identical cells, for growth and repair.
- **Meiosis** makes 4 different cells, each with half the chromosomes. These become sperm or eggs.

Remember the phases of mitosis as **PMAT**: prophase, metaphase, anaphase, telophase.

## Genetics
A **gene** is a section of DNA. Versions of the same gene are called **alleles**. A dominant allele shows its effect with one copy, while a recessive allele needs two. In DNA, A pairs with T, and C pairs with G.
"""

CARDS = [
    (S, "Nucleus", "The part of a plant or animal cell that contains its DNA and controls its activities."),
    (S, "What three things do plant cells have that animal cells don't?", "A cell wall, a large permanent vacuole and, in green parts, chloroplasts."),
    (P, "Word equation for photosynthesis", "Carbon dioxide + water → glucose + oxygen, using light energy."),
    (P, "What are the three main limiting factors of photosynthesis?", "Light intensity, carbon dioxide concentration and temperature."),
    (R, "Word equation for aerobic respiration", "Glucose + oxygen → carbon dioxide + water. Energy is released."),
    (R, "ATP", "The molecule that carries energy from respiration to the processes that need it."),
    (R, "What does anaerobic respiration make in muscles?", "Lactic acid."),
    (D, "Mitosis or meiosis: which is for growth and repair?", "Mitosis. It makes two identical cells."),
    (D, "PMAT", "The phases of mitosis: prophase, metaphase, anaphase, telophase."),
    (G, "Allele", "A version of a gene, such as the blue-eye and brown-eye versions."),
    (G, "What does a recessive allele need to show its effect?", "Two copies, one from each parent."),
    (G, "DNA base pairs", "A pairs with T. C pairs with G."),
]


def _node(label, *children):
    return {"label": label, "children": [c if isinstance(c, dict) else {"label": c, "children": []} for c in children]}


MAP = _node(
    "Cell Biology",
    _node(S, "Nucleus", "Cell membrane", _node("Plant cells only", "Cell wall", "Chloroplasts")),
    _node(P, "Happens in chloroplasts", "Makes glucose and oxygen", _node("Limiting factors", "Light", "Carbon dioxide", "Temperature")),
    _node(R, _node("Aerobic", "Uses oxygen", "Most ATP"), _node("Anaerobic", "Lactic acid", "Ethanol in yeast")),
    _node(D, _node("Mitosis", "2 identical cells"), _node("Meiosis", "4 different cells")),
    _node(G, "DNA and genes", "Alleles", "A–T and C–G pairs"),
)


def _question(row, workspace_id, seed, **extra):
    topic, level, text, answer, wrong, why = row
    options = [answer, *wrong]
    random.Random(seed).shuffle(options)
    return Question(type="mcq", topic=topic, difficulty=level, text=text, options=options, answer=answer,
                    explanation=why, workspace_id=workspace_id, **extra)


def add_sample_course(user):
    """Adds the course to the session. The quiz history is sample data and is labelled that way in the app."""
    now = utcnow()
    ws = Workspace(name="Cell Biology", is_sample=True, user_id=user.id)
    db.session.add(ws)
    db.session.flush()
    plain = NOTES.replace("## ", "").replace("**", "")
    ws.documents.append(Document(filename="cell-biology-basics.txt", mime="text/plain", data=plain.encode(), text=plain, chars=len(plain),
                                 chunks=[Chunk(text=part.strip()) for part in NOTES.replace("**", "").split("## ") if part.strip()]))
    ws.notes.append(Note(title="Cell Biology basics", content=NOTES))
    ws.decks.append(Deck(title="Cell Biology essentials", cards=[{"topic": t, "front": f, "back": b} for t, f, b in CARDS]))
    ws.mindmaps.append(MindMap(title="Cell Biology", tree=MAP))
    for title, days_ago, marks, rows in QUIZZES:
        when = now - timedelta(days=days_ago)
        quiz = Quiz(title=title, workspace_id=ws.id, created_at=when, submitted_at=when, score=100 * marks.count("1") // len(marks))
        for i, (row, mark) in enumerate(zip(rows, marks)):
            right = mark == "1"
            quiz.questions.append(_question(row, ws.id, i + days_ago, position=i, answered_at=when, is_correct=right,
                                            given_answer=row[3] if right else row[4][0]))
        db.session.add(quiz)
    for i, row in enumerate(BANK):
        db.session.add(_question(row, ws.id, i))
    return ws

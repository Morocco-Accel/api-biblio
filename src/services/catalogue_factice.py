"""Sample catalogue (livres, auteurs, éditeurs) for testing. Runs at startup when SEED_MOCK_CATALOGUE is true.

Titles, authors and years are real works (year = first publication). Publishers are the main publisher
of each work, not a specific edition. ISBNs are generated (prefix 979999) and are NOT real ISBNs.
Prices and stock are placeholders.

Idempotent: each run inserts only what is missing, matched by ISBN for books, by name for publishers
and by (nom, prenom) for authors. Before that, it removes the rows from the first, fictitious version
of this catalogue (titles starting "Livre de test", publishers "Éditions Test …", authors "Auteur Test").
"""

from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from src.models import Auteur, Editeur, Livre

# key: (nom, pays)
EDITEURS = {
    "gallimard": ("Gallimard", "France"),
    "flammarion": ("Flammarion", "France"),
    "seuil": ("Éditions du Seuil", "France"),
    "albin": ("Albin Michel", "France"),
    "grasset": ("Grasset", "France"),
    "minuit": ("Éditions de Minuit", "France"),
    "laffont": ("Robert Laffont", "France"),
    "denoel": ("Denoël", "France"),
    "julliard": ("Julliard", "France"),
    "lattes": ("Éditions Jean-Claude Lattès", "France"),
    "presence_africaine": ("Présence africaine", "France"),
    "nea": ("Nouvelles Éditions Africaines", "Sénégal"),
    "penguin": ("Penguin Books", "Royaume-Uni"),
    "oup": ("Oxford University Press", "Royaume-Uni"),
    "random": ("Random House", "États-Unis"),
}

# key: (nom, prenom, nationalité)
AUTEURS = {
    "saint_exupery": ("Saint-Exupéry", "Antoine de", "Française"),
    "camus": ("Camus", "Albert", "Française"),
    "hugo": ("Hugo", "Victor", "Française"),
    "flaubert": ("Flaubert", "Gustave", "Française"),
    "dumas": ("Dumas", "Alexandre", "Française"),
    "zola": ("Zola", "Émile", "Française"),
    "mauriac": ("Mauriac", "François", "Française"),
    "stendhal": ("Stendhal", None, "Française"),
    "voltaire": ("Voltaire", None, "Française"),
    "baudelaire": ("Baudelaire", "Charles", "Française"),
    "proust": ("Proust", "Marcel", "Française"),
    "alain_fournier": ("Alain-Fournier", "Henri", "Française"),
    "maupassant": ("Maupassant", "Guy de", "Française"),
    "celine": ("Céline", "Louis-Ferdinand", "Française"),
    "laclos": ("Laclos", "Pierre Choderlos de", "Française"),
    "verne": ("Verne", "Jules", "Française"),
    "balzac": ("Balzac", "Honoré de", "Française"),
    "sand": ("Sand", "George", "Française"),
    "vian": ("Vian", "Boris", "Française"),
    "sartre": ("Sartre", "Jean-Paul", "Française"),
    "beauvoir": ("Beauvoir", "Simone de", "Française"),
    "duras": ("Duras", "Marguerite", "Française"),
    "modiano": ("Modiano", "Patrick", "Française"),
    "le_clezio": ("Le Clézio", "J. M. G.", "Française"),
    "moliere": ("Molière", None, "Française"),
    "racine": ("Racine", "Jean", "Française"),
    "corneille": ("Corneille", "Pierre", "Française"),
    "rabelais": ("Rabelais", "François", "Française"),
    "montesquieu": ("Montesquieu", "Charles-Louis de Secondat", "Française"),
    "rousseau": ("Rousseau", "Jean-Jacques", "Française"),
    "kundera": ("Kundera", "Milan", "Tchèque"),
    "kafka": ("Kafka", "Franz", "Tchèque"),
    "anne_frank": ("Frank", "Anne", "Néerlandaise"),
    "coelho": ("Coelho", "Paulo", "Brésilienne"),
    "eco": ("Eco", "Umberto", "Italienne"),
    "suskind": ("Süskind", "Patrick", "Allemande"),
    "hesse": ("Hesse", "Hermann", "Allemande"),
    "dostoievski": ("Dostoïevski", "Fiodor", "Russe"),
    "tolstoi": ("Tolstoï", "Léon", "Russe"),
    "boulgakov": ("Boulgakov", "Mikhaïl", "Russe"),
    "marquez": ("García Márquez", "Gabriel", "Colombienne"),
    "cervantes": ("Cervantes", "Miguel de", "Espagnole"),
    "orwell": ("Orwell", "George", "Britannique"),
    "austen": ("Austen", "Jane", "Britannique"),
    "stoker": ("Stoker", "Bram", "Irlandaise"),
    "shelley": ("Shelley", "Mary", "Britannique"),
    "melville": ("Melville", "Herman", "Américaine"),
    "emily_bronte": ("Brontë", "Emily", "Britannique"),
    "charlotte_bronte": ("Brontë", "Charlotte", "Britannique"),
    "tolkien": ("Tolkien", "J. R. R.", "Britannique"),
    "bradbury": ("Bradbury", "Ray", "Américaine"),
    "huxley": ("Huxley", "Aldous", "Britannique"),
    "twain": ("Twain", "Mark", "Américaine"),
    "hemingway": ("Hemingway", "Ernest", "Américaine"),
    "woolf": ("Woolf", "Virginia", "Britannique"),
    "joyce": ("Joyce", "James", "Irlandaise"),
    "dickens": ("Dickens", "Charles", "Britannique"),
    "doyle": ("Doyle", "Arthur Conan", "Britannique"),
    "christie": ("Christie", "Agatha", "Britannique"),
    "carroll": ("Carroll", "Lewis", "Britannique"),
    "defoe": ("Defoe", "Daniel", "Britannique"),
    "cooper": ("Cooper", "James Fenimore", "Américaine"),
    "swift": ("Swift", "Jonathan", "Irlandaise"),
    "chraibi": ("Chraïbi", "Driss", "Marocaine"),
    "ben_jelloun": ("Ben Jelloun", "Tahar", "Marocaine"),
    "djebar": ("Djebar", "Assia", "Algérienne"),
    "kateb": ("Kateb", "Yacine", "Algérienne"),
    "maalouf": ("Maalouf", "Amin", "Libanaise"),
    "slimani": ("Slimani", "Leïla", "Marocaine"),
    "ba": ("Bâ", "Mariama", "Sénégalaise"),
    "cesaire": ("Césaire", "Aimé", "Martiniquaise"),
    "khadra": ("Khadra", "Yasmina", "Algérienne"),
    "mernissi": ("Mernissi", "Fatima", "Marocaine"),
}

# (titre, année de première publication, clé éditeur, clés auteurs)
LIVRES = [
    ("Le Petit Prince", 1943, "gallimard", ("saint_exupery",)),
    ("L'Étranger", 1942, "gallimard", ("camus",)),
    ("La Peste", 1947, "gallimard", ("camus",)),
    ("Le Mythe de Sisyphe", 1942, "gallimard", ("camus",)),
    ("Noces", 1939, "gallimard", ("camus",)),
    ("Les Misérables", 1862, "flammarion", ("hugo",)),
    ("Notre-Dame de Paris", 1831, "flammarion", ("hugo",)),
    ("Quatrevingt-treize", 1874, "flammarion", ("hugo",)),
    ("Madame Bovary", 1857, "gallimard", ("flaubert",)),
    ("L'Éducation sentimentale", 1869, "gallimard", ("flaubert",)),
    ("Le Comte de Monte-Cristo", 1844, "laffont", ("dumas",)),
    ("Les Trois Mousquetaires", 1844, "laffont", ("dumas",)),
    ("Vingt ans après", 1845, "laffont", ("dumas",)),
    ("Germinal", 1885, "grasset", ("zola",)),
    ("L'Assommoir", 1877, "grasset", ("zola",)),
    ("Thérèse Desqueyroux", 1927, "grasset", ("mauriac",)),
    ("Le Nœud de vipères", 1932, "grasset", ("mauriac",)),
    ("Le Rouge et le Noir", 1830, "seuil", ("stendhal",)),
    ("La Chartreuse de Parme", 1839, "seuil", ("stendhal",)),
    ("Candide", 1759, "flammarion", ("voltaire",)),
    ("Les Fleurs du mal", 1857, "gallimard", ("baudelaire",)),
    ("Du côté de chez Swann", 1913, "gallimard", ("proust",)),
    ("À l'ombre des jeunes filles en fleurs", 1919, "gallimard", ("proust",)),
    ("Le Grand Meaulnes", 1913, "gallimard", ("alain_fournier",)),
    ("Le Horla", 1887, "flammarion", ("maupassant",)),
    ("Bel-Ami", 1885, "albin", ("maupassant",)),
    ("Boule de suif", 1880, "albin", ("maupassant",)),
    ("Une vie", 1883, "albin", ("maupassant",)),
    ("Voyage au bout de la nuit", 1932, "gallimard", ("celine",)),
    ("Mort à crédit", 1936, "gallimard", ("celine",)),
    ("Les Liaisons dangereuses", 1782, "laffont", ("laclos",)),
    ("Vingt mille lieues sous les mers", 1870, "flammarion", ("verne",)),
    ("Le Tour du monde en quatre-vingts jours", 1873, "flammarion", ("verne",)),
    ("Michel Strogoff", 1876, "flammarion", ("verne",)),
    ("Le Père Goriot", 1835, "gallimard", ("balzac",)),
    ("Eugénie Grandet", 1833, "gallimard", ("balzac",)),
    ("La Mare au diable", 1846, "albin", ("sand",)),
    ("L'Écume des jours", 1947, "grasset", ("vian",)),
    ("La Nausée", 1938, "gallimard", ("sartre",)),
    ("Huis clos", 1944, "gallimard", ("sartre",)),
    ("L'Invitée", 1943, "gallimard", ("beauvoir",)),
    ("Moderato cantabile", 1958, "minuit", ("duras",)),
    ("L'Amant", 1984, "minuit", ("duras",)),
    ("Rue des boutiques obscures", 1978, "gallimard", ("modiano",)),
    ("Le Procès-verbal", 1963, "gallimard", ("le_clezio",)),
    ("L'Insoutenable Légèreté de l'être", 1984, "gallimard", ("kundera",)),
    ("Le Misanthrope", 1666, "flammarion", ("moliere",)),
    ("Phèdre", 1677, "flammarion", ("racine",)),
    ("Le Cid", 1637, "flammarion", ("corneille",)),
    ("Gargantua", 1534, "flammarion", ("rabelais",)),
    ("Lettres persanes", 1721, "flammarion", ("montesquieu",)),
    ("Du contrat social", 1762, "flammarion", ("rousseau",)),
    ("Émile ou De l'éducation", 1762, "flammarion", ("rousseau",)),
    ("Le Journal d'Anne Frank", 1947, "albin", ("anne_frank",)),
    ("Le Parfum", 1985, "laffont", ("suskind",)),
    ("L'Alchimiste", 1988, "laffont", ("coelho",)),
    ("Le Nom de la rose", 1980, "grasset", ("eco",)),
    ("Le Procès", 1925, "gallimard", ("kafka",)),
    ("La Métamorphose", 1915, "gallimard", ("kafka",)),
    ("Siddhartha", 1922, "albin", ("hesse",)),
    ("Crime et Châtiment", 1866, "gallimard", ("dostoievski",)),
    ("Les Frères Karamazov", 1880, "gallimard", ("dostoievski",)),
    ("Guerre et Paix", 1869, "gallimard", ("tolstoi",)),
    ("Anna Karénine", 1877, "gallimard", ("tolstoi",)),
    ("Le Maître et Marguerite", 1967, "laffont", ("boulgakov",)),
    ("Cent ans de solitude", 1967, "seuil", ("marquez",)),
    ("Don Quichotte", 1605, "gallimard", ("cervantes",)),
    ("1984", 1949, "penguin", ("orwell",)),
    ("La Ferme des animaux", 1945, "penguin", ("orwell",)),
    ("Orgueil et Préjugés", 1813, "penguin", ("austen",)),
    ("Raison et sentiments", 1811, "penguin", ("austen",)),
    ("Dracula", 1897, "penguin", ("stoker",)),
    ("Frankenstein", 1818, "penguin", ("shelley",)),
    ("Moby Dick", 1851, "penguin", ("melville",)),
    ("Les Hauts de Hurlevent", 1847, "penguin", ("emily_bronte",)),
    ("Jane Eyre", 1847, "penguin", ("charlotte_bronte",)),
    ("La Communauté de l'anneau", 1954, "oup", ("tolkien",)),
    ("Le Hobbit", 1937, "oup", ("tolkien",)),
    ("Fahrenheit 451", 1953, "random", ("bradbury",)),
    ("Le Meilleur des mondes", 1932, "penguin", ("huxley",)),
    ("Les Aventures de Tom Sawyer", 1876, "random", ("twain",)),
    ("Les Aventures de Huckleberry Finn", 1884, "random", ("twain",)),
    ("Le Vieil Homme et la Mer", 1952, "gallimard", ("hemingway",)),
    ("Mrs Dalloway", 1925, "penguin", ("woolf",)),
    ("Ulysse", 1922, "penguin", ("joyce",)),
    ("Dublinois", 1914, "penguin", ("joyce",)),
    ("De grandes espérances", 1861, "penguin", ("dickens",)),
    ("Oliver Twist", 1838, "penguin", ("dickens",)),
    ("Une étude en rouge", 1887, "penguin", ("doyle",)),
    ("Le Chien des Baskerville", 1902, "penguin", ("doyle",)),
    ("Le Crime de l'Orient-Express", 1934, "penguin", ("christie",)),
    ("Alice au pays des merveilles", 1865, "penguin", ("carroll",)),
    ("Robinson Crusoé", 1719, "oup", ("defoe",)),
    ("Le Dernier des Mohicans", 1826, "random", ("cooper",)),
    ("Les Voyages de Gulliver", 1726, "oup", ("swift",)),
    ("Le Passé simple", 1954, "denoel", ("chraibi",)),
    ("Harrouda", 1973, "denoel", ("chraibi",)),
    ("La Nuit sacrée", 1987, "seuil", ("ben_jelloun",)),
    ("L'Enfant de sable", 1985, "seuil", ("ben_jelloun",)),
    ("Le Racisme expliqué à ma fille", 1998, "seuil", ("ben_jelloun",)),
    ("Les Enfants du nouveau monde", 1962, "julliard", ("djebar",)),
    ("Nedjma", 1956, "seuil", ("kateb",)),
    ("Léon l'Africain", 1986, "lattes", ("maalouf",)),
    ("Les Croisades vues par les Arabes", 1983, "lattes", ("maalouf",)),
    ("Chanson douce", 2016, "gallimard", ("slimani",)),
    ("Une si longue lettre", 1979, "nea", ("ba",)),
    ("Cahier d'un retour au pays natal", 1939, "presence_africaine", ("cesaire",)),
    ("Les Hirondelles de Kaboul", 2002, "julliard", ("khadra",)),
    ("L'Attentat", 2005, "julliard", ("khadra",)),
    ("Le Harem politique", 1987, "albin", ("mernissi",)),
]

# Prefix of the generated ISBNs. The first version used 978999, so the two never collide.
PREFIXE_ISBN = "979999"


def isbn13(corps12: str) -> str:
    """Complete 12 digits with the ISBN-13 check digit."""
    somme = sum(int(chiffre) * (1 if i % 2 == 0 else 3) for i, chiffre in enumerate(corps12))
    return corps12 + str((10 - somme % 10) % 10)


def supprimer_ancien_catalogue_factice(db: Session) -> int:
    """Remove the rows from the first, fictitious version of the catalogue. Returns how many books were removed."""
    anciens = db.scalars(select(Livre).where(Livre.titre_fr.like("Livre de test %"))).all()
    for livre in anciens:
        db.delete(livre)
    db.flush()
    for editeur in db.scalars(select(Editeur).where(Editeur.nom_fr.like("Éditions Test %"))).all():
        if not editeur.livres:
            db.delete(editeur)
    for auteur in db.scalars(select(Auteur).where(Auteur.nom_fr == "Auteur Test")).all():
        if not auteur.livres:
            db.delete(auteur)
    db.flush()
    return len(anciens)


def semer_catalogue_factice(db: Session) -> dict[str, int]:
    """Remove the old fictitious rows, then insert the missing books, authors and publishers.
    Returns the counts created, plus the number of old rows removed."""
    crees = {"livres": 0, "auteurs": 0, "editeurs": 0, "anciens_supprimes": 0}
    try:
        crees["anciens_supprimes"] = supprimer_ancien_catalogue_factice(db)

        editeurs: dict[str, Editeur] = {}
        for cle, (nom, pays) in EDITEURS.items():
            editeur = db.scalar(select(Editeur).where(Editeur.nom_fr == nom))
            if editeur is None:
                editeur = Editeur(nom_fr=nom, pays=pays)
                db.add(editeur)
                crees["editeurs"] += 1
            editeurs[cle] = editeur

        auteurs: dict[str, Auteur] = {}
        for cle, (nom, prenom, nationalite) in AUTEURS.items():
            auteur = db.scalar(select(Auteur).where(Auteur.nom_fr == nom, Auteur.prenom_fr == prenom))
            if auteur is None:
                auteur = Auteur(nom_fr=nom, prenom_fr=prenom, nationalite=nationalite)
                db.add(auteur)
                crees["auteurs"] += 1
            auteurs[cle] = auteur

        db.flush()  # give new publishers and authors their ids before the books reference them

        for numero, (titre, annee, cle_editeur, cles_auteurs) in enumerate(LIVRES, start=1):
            isbn = isbn13(f"{PREFIXE_ISBN}{numero:06d}")
            if db.scalar(select(Livre.id_livre).where(Livre.isbn == isbn)) is not None:
                continue
            db.add(
                Livre(
                    isbn=isbn,
                    titre_fr=titre,
                    description_fr=None,
                    annee_publication=annee,
                    prix_vente=Decimal(80 + (numero * 37) % 180) / 10,  # placeholder, 8.00 to 25.90
                    stock_vente=numero % 9,
                    quantite_totale=1 + numero % 4,
                    editeur=editeurs[cle_editeur],
                    auteurs=[auteurs[c] for c in cles_auteurs],
                )
            )
            crees["livres"] += 1

        db.commit()
    except IntegrityError:
        # Another worker ran at the same moment. The unique ISBN and name rules reject the duplicate.
        db.rollback()
        return {"livres": 0, "auteurs": 0, "editeurs": 0, "anciens_supprimes": 0}
    return crees

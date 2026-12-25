CREATE TABLE alembic_version (
    version_num VARCHAR(32) NOT NULL, 
    CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num)
);

-- Running upgrade  -> 6998252a488d

CREATE TABLE auteur (
    id_auteur INTEGER NOT NULL AUTO_INCREMENT, 
    nom VARCHAR(100) NOT NULL, 
    prenom VARCHAR(100), 
    nationalite VARCHAR(80), 
    PRIMARY KEY (id_auteur)
);

CREATE TABLE categorie (
    id_categorie INTEGER NOT NULL AUTO_INCREMENT, 
    nom VARCHAR(100) NOT NULL, 
    PRIMARY KEY (id_categorie), 
    UNIQUE (nom)
);

CREATE TABLE editeur (
    id_editeur INTEGER NOT NULL AUTO_INCREMENT, 
    nom VARCHAR(150) NOT NULL, 
    pays VARCHAR(80), 
    PRIMARY KEY (id_editeur)
);

CREATE TABLE utilisateur (
    id_utilisateur INTEGER NOT NULL AUTO_INCREMENT, 
    nom VARCHAR(100) NOT NULL, 
    prenom VARCHAR(100) NOT NULL, 
    email VARCHAR(255) NOT NULL, 
    mot_de_passe_hash VARCHAR(255) NOT NULL, 
    `role` VARCHAR(20) NOT NULL, 
    pic_profile VARCHAR(500), 
    telephone VARCHAR(20), 
    date_inscription DATE NOT NULL DEFAULT (CURRENT_DATE), 
    actif BOOL NOT NULL DEFAULT 1, 
    doit_changer_mot_de_passe BOOL NOT NULL DEFAULT 0, 
    PRIMARY KEY (id_utilisateur), 
    UNIQUE (email), 
    CONSTRAINT `role` CHECK (`role` IN ('admin', 'adherent'))
);

CREATE TABLE commande (
    id_commande INTEGER NOT NULL AUTO_INCREMENT, 
    id_utilisateur INTEGER NOT NULL, 
    date_commande DATETIME NOT NULL DEFAULT (CURRENT_TIMESTAMP), 
    statut VARCHAR(20) NOT NULL, 
    montant_total NUMERIC(10, 2) NOT NULL DEFAULT '0', 
    PRIMARY KEY (id_commande), 
    CONSTRAINT ck_commande_montant CHECK (montant_total >= 0), 
    FOREIGN KEY(id_utilisateur) REFERENCES utilisateur (id_utilisateur), 
    CONSTRAINT statutcommande CHECK (statut IN ('en_attente', 'payee', 'expediee', 'livree', 'annulee'))
);

CREATE TABLE livre (
    id_livre INTEGER NOT NULL AUTO_INCREMENT, 
    isbn VARCHAR(13) NOT NULL, 
    titre VARCHAR(255) NOT NULL, 
    description TEXT, 
    quantite_totale INTEGER NOT NULL DEFAULT '1', 
    annee_publication INTEGER, 
    prix_vente NUMERIC(10, 2), 
    stock_vente INTEGER NOT NULL DEFAULT '0', 
    id_editeur INTEGER, 
    id_categorie INTEGER, 
    PRIMARY KEY (id_livre), 
    CONSTRAINT ck_livre_prix_vente CHECK (prix_vente >= 0), 
    CONSTRAINT ck_livre_quantite_totale CHECK (quantite_totale >= 0), 
    CONSTRAINT ck_livre_stock_vente CHECK (stock_vente >= 0), 
    FOREIGN KEY(id_categorie) REFERENCES categorie (id_categorie), 
    FOREIGN KEY(id_editeur) REFERENCES editeur (id_editeur), 
    UNIQUE (isbn)
);

CREATE TABLE panier (
    id_panier INTEGER NOT NULL AUTO_INCREMENT, 
    id_utilisateur INTEGER NOT NULL, 
    statut VARCHAR(20) NOT NULL, 
    date_creation DATETIME NOT NULL DEFAULT (CURRENT_TIMESTAMP), 
    actif_utilisateur INTEGER GENERATED ALWAYS AS (CASE WHEN statut = 'actif' THEN id_utilisateur END) STORED, 
    PRIMARY KEY (id_panier), 
    FOREIGN KEY(id_utilisateur) REFERENCES utilisateur (id_utilisateur), 
    CONSTRAINT statutpanier CHECK (statut IN ('actif', 'valide', 'abandonne'))
);

CREATE UNIQUE INDEX un_panier_actif_par_utilisateur ON panier (actif_utilisateur);

CREATE TABLE exemplaire (
    id_exemplaire INTEGER NOT NULL AUTO_INCREMENT, 
    code_barre VARCHAR(30) NOT NULL, 
    etat VARCHAR(20) NOT NULL, 
    statut VARCHAR(20) NOT NULL, 
    id_livre INTEGER NOT NULL, 
    PRIMARY KEY (id_exemplaire), 
    FOREIGN KEY(id_livre) REFERENCES livre (id_livre) ON DELETE CASCADE, 
    UNIQUE (code_barre), 
    CONSTRAINT etatexemplaire CHECK (etat IN ('neuf', 'bon', 'use', 'abime')), 
    CONSTRAINT statutexemplaire CHECK (statut IN ('disponible', 'emprunte', 'reserve', 'perdu'))
);

CREATE TABLE ligne_commande (
    id_ligne_commande INTEGER NOT NULL AUTO_INCREMENT, 
    id_commande INTEGER NOT NULL, 
    id_livre INTEGER NOT NULL, 
    quantite INTEGER NOT NULL, 
    prix_unitaire NUMERIC(10, 2) NOT NULL, 
    PRIMARY KEY (id_ligne_commande), 
    CONSTRAINT ck_ligne_commande_prix CHECK (prix_unitaire >= 0), 
    CONSTRAINT ck_ligne_commande_quantite CHECK (quantite > 0), 
    FOREIGN KEY(id_commande) REFERENCES commande (id_commande) ON DELETE CASCADE, 
    FOREIGN KEY(id_livre) REFERENCES livre (id_livre)
);

CREATE TABLE ligne_panier (
    id_ligne_panier INTEGER NOT NULL AUTO_INCREMENT, 
    id_panier INTEGER NOT NULL, 
    id_livre INTEGER NOT NULL, 
    type_action VARCHAR(20) NOT NULL, 
    quantite INTEGER NOT NULL DEFAULT '1', 
    PRIMARY KEY (id_ligne_panier), 
    CONSTRAINT ck_ligne_panier_reservation_qte CHECK (type_action = 'achat' OR quantite = 1), 
    CONSTRAINT ck_ligne_panier_quantite CHECK (quantite > 0), 
    FOREIGN KEY(id_livre) REFERENCES livre (id_livre), 
    FOREIGN KEY(id_panier) REFERENCES panier (id_panier) ON DELETE CASCADE, 
    CONSTRAINT uq_ligne_panier_livre UNIQUE (id_panier, id_livre), 
    CONSTRAINT typeaction CHECK (type_action IN ('reservation', 'achat'))
);

CREATE TABLE livre_auteur (
    id_livre INTEGER NOT NULL, 
    id_auteur INTEGER NOT NULL, 
    PRIMARY KEY (id_livre, id_auteur), 
    FOREIGN KEY(id_auteur) REFERENCES auteur (id_auteur) ON DELETE CASCADE, 
    FOREIGN KEY(id_livre) REFERENCES livre (id_livre) ON DELETE CASCADE
);

CREATE TABLE reservation (
    id_reservation INTEGER NOT NULL AUTO_INCREMENT, 
    id_utilisateur INTEGER NOT NULL, 
    id_livre INTEGER NOT NULL, 
    date_reservation DATETIME NOT NULL DEFAULT (CURRENT_TIMESTAMP), 
    statut VARCHAR(20) NOT NULL, 
    PRIMARY KEY (id_reservation), 
    FOREIGN KEY(id_livre) REFERENCES livre (id_livre), 
    FOREIGN KEY(id_utilisateur) REFERENCES utilisateur (id_utilisateur), 
    CONSTRAINT statutreservation CHECK (statut IN ('en_attente', 'prete', 'annulee', 'honoree'))
);

CREATE TABLE emprunt (
    id_emprunt INTEGER NOT NULL AUTO_INCREMENT, 
    id_utilisateur INTEGER NOT NULL, 
    id_exemplaire INTEGER NOT NULL, 
    date_emprunt DATE NOT NULL DEFAULT (CURRENT_DATE), 
    date_retour_prevue DATE NOT NULL, 
    date_retour_effective DATE, 
    exemplaire_actif INTEGER GENERATED ALWAYS AS (CASE WHEN date_retour_effective IS NULL THEN id_exemplaire END) STORED, 
    PRIMARY KEY (id_emprunt), 
    CONSTRAINT ck_emprunt_dates CHECK (date_retour_prevue >= date_emprunt), 
    FOREIGN KEY(id_exemplaire) REFERENCES exemplaire (id_exemplaire), 
    FOREIGN KEY(id_utilisateur) REFERENCES utilisateur (id_utilisateur)
);

CREATE UNIQUE INDEX one_active_loan_per_copy ON emprunt (exemplaire_actif);

CREATE TABLE amende (
    id_amende INTEGER NOT NULL AUTO_INCREMENT, 
    id_emprunt INTEGER NOT NULL, 
    montant NUMERIC(8, 2) NOT NULL, 
    payee BOOL NOT NULL DEFAULT 0, 
    PRIMARY KEY (id_amende), 
    CONSTRAINT ck_amende_montant CHECK (montant >= 0), 
    FOREIGN KEY(id_emprunt) REFERENCES emprunt (id_emprunt)
);

INSERT INTO alembic_version (version_num) VALUES ('6998252a488d');

-- Running upgrade 6998252a488d -> 19513afb0f60

CREATE TABLE jeton_rafraichissement (
    id_jeton INTEGER NOT NULL AUTO_INCREMENT, 
    id_utilisateur INTEGER NOT NULL, 
    token_hash VARCHAR(64) NOT NULL, 
    date_creation DATETIME NOT NULL DEFAULT (CURRENT_TIMESTAMP), 
    date_expiration DATETIME NOT NULL, 
    revoque BOOL NOT NULL DEFAULT 0, 
    PRIMARY KEY (id_jeton), 
    FOREIGN KEY(id_utilisateur) REFERENCES utilisateur (id_utilisateur) ON DELETE CASCADE, 
    UNIQUE (token_hash)
);

CREATE INDEX ix_jeton_rafraichissement_id_utilisateur ON jeton_rafraichissement (id_utilisateur);

UPDATE alembic_version SET version_num='19513afb0f60' WHERE alembic_version.version_num = '6998252a488d';

-- Running upgrade 19513afb0f60 -> d63af98486b5

ALTER TABLE utilisateur DROP CONSTRAINT role;

ALTER TABLE utilisateur ADD CONSTRAINT role CHECK (role IN ('super_admin', 'admin', 'adherent'));

UPDATE alembic_version SET version_num='d63af98486b5' WHERE alembic_version.version_num = '19513afb0f60';

-- Running upgrade d63af98486b5 -> 31f856ae6b83

CREATE TABLE favori (
    id_utilisateur INTEGER NOT NULL, 
    id_livre INTEGER NOT NULL, 
    date_ajout DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP, 
    PRIMARY KEY (id_utilisateur, id_livre), 
    FOREIGN KEY(id_livre) REFERENCES livre (id_livre) ON DELETE CASCADE, 
    FOREIGN KEY(id_utilisateur) REFERENCES utilisateur (id_utilisateur) ON DELETE CASCADE
);

UPDATE alembic_version SET version_num='31f856ae6b83' WHERE alembic_version.version_num = 'd63af98486b5';

-- Running upgrade 31f856ae6b83 -> b7c2e9d4a1f3

ALTER TABLE livre CHANGE titre titre_fr VARCHAR(255) NOT NULL;

ALTER TABLE livre ADD COLUMN titre_ar VARCHAR(255);

ALTER TABLE livre CHANGE description description_fr TEXT NULL;

ALTER TABLE livre ADD COLUMN description_ar TEXT;

ALTER TABLE categorie CHANGE nom nom_fr VARCHAR(100) NOT NULL;

ALTER TABLE categorie ADD COLUMN nom_ar VARCHAR(100);

ALTER TABLE editeur CHANGE nom nom_fr VARCHAR(150) NOT NULL;

ALTER TABLE editeur ADD COLUMN nom_ar VARCHAR(150);

ALTER TABLE auteur CHANGE nom nom_fr VARCHAR(100) NOT NULL;

ALTER TABLE auteur CHANGE prenom prenom_fr VARCHAR(100) NULL;

ALTER TABLE auteur ADD COLUMN nom_ar VARCHAR(100);

ALTER TABLE auteur ADD COLUMN prenom_ar VARCHAR(100);

ALTER TABLE utilisateur CHANGE nom nom_fr VARCHAR(100) NOT NULL;

ALTER TABLE utilisateur CHANGE prenom prenom_fr VARCHAR(100) NOT NULL;

ALTER TABLE utilisateur ADD COLUMN nom_ar VARCHAR(100);

ALTER TABLE utilisateur ADD COLUMN prenom_ar VARCHAR(100);

UPDATE alembic_version SET version_num='b7c2e9d4a1f3' WHERE alembic_version.version_num = '31f856ae6b83';


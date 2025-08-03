from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QGroupBox,
    QDateEdit, QLineEdit, QCalendarWidget, QFileDialog, QGridLayout, QTabWidget, QComboBox,
    QSpacerItem, QSizePolicy, QScrollArea
)
from PyQt5.QtCore import Qt, QDate, QLocale
from PyQt5.QtGui import QDoubleValidator
from app.utils.utils import resource_path, set_app_icon, apply_euro_mask, validate_excel_file

def onglet_label(txt):
    lab = QLabel(txt)
    lab.setAlignment(Qt.AlignVCenter | Qt.AlignLeft)
    lab.setProperty("class", "OngletLabel")
    return lab

def setup_ui_fields(self):
    layout = QVBoxLayout(self)
    layout.setSpacing(18)
    layout.setContentsMargins(22, 20, 22, 20)

    # ----------- HEADER SOURCE -----------
    source_row = QHBoxLayout()
    lbl_source = QLabel("Source des données :")
    lbl_source.setFixedWidth(170)
    lbl_source.setAlignment(Qt.AlignCenter)
    self.source_combo = QComboBox()
    self.source_combo.addItem("Excel local", "local")
    self.source_combo.addItem("Google Sheets (Drive)", "drive")
    self.source_combo.setFixedWidth(240)
    self.input_mode = "local"
    self.source_combo.currentIndexChanged.connect(self.on_source_changed)
    source_row.addWidget(lbl_source, 0)
    source_row.addWidget(self.source_combo, 1)
    source_row.addSpacerItem(QSpacerItem(15, 20, QSizePolicy.Expanding))
    layout.addLayout(source_row)

    # --------- FICHIER SOURCE ---------
    file_row = QHBoxLayout()
    lbl_file = QLabel("Fichier source :")
    lbl_file.setFixedWidth(170)
    lbl_file.setAlignment(Qt.AlignCenter)
    self.input_excel_file = QLineEdit(self.excel_file if hasattr(self, 'excel_file') and self.excel_file else "")
    self.input_excel_file.setReadOnly(True)
    self.input_excel_file.setMinimumWidth(370)
    self.input_excel_file.textChanged.connect(self.validate_excel_file)
    self.btn_browse = QPushButton("📂 Parcourir")
    self.btn_browse.clicked.connect(self.choose_excel_file)
    self.btn_choose_drive = QPushButton("🔗 Sheets Drive")
    self.btn_choose_drive.setVisible(False)
    self.btn_choose_drive.clicked.connect(self.open_drive_connect)
    self.btn_clear = QPushButton("❌ Supprimer")
    self.btn_clear.clicked.connect(self.clear_excel_file)
    file_row.addWidget(lbl_file, 0)
    file_row.addWidget(self.input_excel_file, 1)
    file_row.addWidget(self.btn_browse, 0)
    file_row.addWidget(self.btn_choose_drive, 0)
    file_row.addWidget(self.btn_clear, 0)
    layout.addLayout(file_row)
    self.validate_excel_file()

    layout.addSpacing(10)

    # ---------- DATE BAR ----------
    date_row = QHBoxLayout()
    label_date = QLabel("Sélectionnez la date :")
    label_date.setAlignment(Qt.AlignCenter)
    date_row.addWidget(label_date)
    self.date_edit = QDateEdit(QDate.currentDate())
    self.date_edit.setDisplayFormat("dd/MM/yyyy")
    self.date_edit.setFixedWidth(125)
    self.date_edit.setCalendarPopup(True)
    self.date_edit.setLocale(QLocale(QLocale.French, QLocale.France))
    calendar = self.date_edit.calendarWidget()
    calendar.setMinimumWidth(380)
    calendar.setFixedHeight(270)
    calendar.setGridVisible(True)
    calendar.setFirstDayOfWeek(Qt.Monday)
    calendar.setLocale(QLocale(QLocale.French, QLocale.France))
    calendar.setHorizontalHeaderFormat(QCalendarWidget.ShortDayNames)
    calendar.setStyleSheet("""
        QCalendarWidget QToolButton { font-size: 15px; }
        QCalendarWidget QTableView { font-size: 15px; min-width: 350px; }
        QCalendarWidget QWidget { font-size: 14px; }
        QCalendarWidget QHeaderView::section { font-size: 15px; }
    """)
    self.date_edit.dateChanged.connect(self.on_date_or_file_changed)
    date_row.addWidget(self.date_edit)
    self.info_label = QLabel("")
    self.info_label.setAlignment(Qt.AlignCenter)
    date_row.addWidget(self.info_label)
    date_row.addStretch(1)
    layout.addLayout(date_row)
    layout.addSpacing(16)

    # ---------- TABS PRINCIPALES ----------
    self.tabs = QTabWidget()
    self.tabs.setTabPosition(QTabWidget.North)
    self.tabs.setMovable(False)
    self.tabs.setStyleSheet("QTabBar::tab { height: 28px; min-width: 135px; font-size: 14px; }")
    layout.addWidget(self.tabs, 1)
    layout.addSpacing(14)

    self.double_validator = QDoubleValidator(0.0, 9999999.99, 2, self)
    self.double_validator.setNotation(QDoubleValidator.StandardNotation)

    # ------------- ONGLET RECETTES -------------
    recettes_tab = QWidget()
    recettes_layout = QVBoxLayout(recettes_tab)
    recettes_layout.setContentsMargins(4, 8, 4, 8)
    recettes_scroll = QScrollArea()
    recettes_scroll.setWidgetResizable(True)
    recettes_content = QWidget()
    recettes_scroll.setWidget(recettes_content)
    recettes_content_layout = QVBoxLayout(recettes_content)
    recettes_content_layout.setSpacing(18)
    recettes_content_layout.setContentsMargins(10, 15, 10, 12)
    recettes_box = QGroupBox("Recettes journalières")
    recettes_box_layout = QGridLayout(recettes_box)
    recettes_box_layout.setVerticalSpacing(13)
    recettes_box_layout.setContentsMargins(20, 16, 20, 16)
    recettes_labels = [
        ("5,5% :", 'input_55', 'ca_y1_55', 210),
        ("10% :", 'input_10', 'ca_y1_10', 210),
        ("20% :", 'input_20', 'ca_y1_20', 210),
        ("Total TTC :", 'input_total_ttc', 'ca_y1_ttc', 210),
        ("Total HT :", 'input_total_ht', 'ca_y1_ht', 210),
    ]
    for row, (lab, input_name, ca_label_name, width) in enumerate(recettes_labels):
        label = onglet_label(lab)
        label.setStyleSheet("font-size: 14px; font-weight: 600;")
        label.setFixedWidth(width)
        setattr(self, input_name, QLineEdit())
        getattr(self, input_name).setValidator(self.double_validator)
        if 'total' in input_name:
            getattr(self, input_name).setReadOnly(True)
        field = getattr(self, input_name)
        field.setMinimumWidth(140)
        field.setMaximumWidth(230)
        ca_label = QLabel("CA N-1 : -")
        ca_label.setFixedWidth(140)
        setattr(self, ca_label_name, ca_label)
        recettes_box_layout.addWidget(label, row, 0)
        recettes_box_layout.addWidget(field, row, 1)
        recettes_box_layout.addWidget(ca_label, row, 2)
    recettes_content_layout.addWidget(recettes_box)

    # --- Couverts et Autres ---
    autres_group = QGroupBox("Couverts et Autres")
    autres_layout = QGridLayout(autres_group)
    autres_layout.setVerticalSpacing(13)
    autres_layout.setContentsMargins(20, 16, 20, 16)
    self.input_couverts = QLineEdit()
    self.input_couverts.setValidator(self.double_validator)
    self.input_gobelet = QLineEdit()
    self.input_gobelet.setValidator(self.double_validator)
    autres = [
        ("Nombre de couverts :", self.input_couverts, 210),
        ("Gobelet + ou - :", self.input_gobelet, 210),
    ]
    for row, (lab, field, width) in enumerate(autres):
        label = onglet_label(lab)
        label.setStyleSheet("font-size: 14px; font-weight: 600;")
        label.setFixedWidth(width)
        autres_layout.addWidget(label, row, 0)
        field.setMinimumWidth(140)
        field.setMaximumWidth(230)
        autres_layout.addWidget(field, row, 1)
    recettes_content_layout.addWidget(autres_group)
    recettes_content_layout.addStretch(1)
    recettes_layout.addWidget(recettes_scroll)
    self.tabs.addTab(recettes_tab, "Recettes")

    # ------------- ONGLET PAIEMENTS -------------
    paiements_tab = QWidget()
    paiements_layout = QVBoxLayout(paiements_tab)
    paiements_layout.setContentsMargins(4, 8, 4, 8)
    paiements_scroll = QScrollArea()
    paiements_scroll.setWidgetResizable(True)
    paiements_content = QWidget()
    paiements_scroll.setWidget(paiements_content)
    paiements_content_layout = QVBoxLayout(paiements_content)
    paiements_content_layout.setSpacing(18)
    paiements_content_layout.setContentsMargins(10, 15, 10, 12)
    caisse_box = QGroupBox("Pourboire et CB")
    caisse_box_layout = QGridLayout(caisse_box)
    caisse_box_layout.setVerticalSpacing(13)
    caisse_box_layout.setContentsMargins(20, 16, 20, 16)
    self.input_caisse = QLineEdit()
    self.input_caisse.setValidator(self.double_validator)
    self.input_tip = QLineEdit()
    self.input_tip.setValidator(self.double_validator)
    self.input_total_z_tpe = QLineEdit()
    self.input_total_z_tpe.setValidator(self.double_validator)
    self.input_cb_net = QLineEdit()
    self.input_cb_net.setReadOnly(True)
    paiements = [
        ("Données caisse :", self.input_caisse, 230),
        ("Données TIPSI :", self.input_tip, 230),
        ("Total Z TPE / CB en banque :", self.input_total_z_tpe, 230),
        ("CB net de pourboires et de CC (= Z caisse) :", self.input_cb_net, 230),
    ]
    for row, (lab, field, width) in enumerate(paiements):
        label = onglet_label(lab)
        label.setStyleSheet("font-size: 14px; font-weight: 600;")
        label.setFixedWidth(330)
        caisse_box_layout.addWidget(label, row, 0)
        field.setMinimumWidth(140)
        field.setMaximumWidth(230)
        caisse_box_layout.addWidget(field, row, 1)
    paiements_content_layout.addWidget(caisse_box)
    paiements_content_layout.addStretch(1)
    paiements_layout.addWidget(paiements_scroll)
    self.tabs.addTab(paiements_tab, "Paiements & CB")

    # ------------- ONGLET SOLDE & AUTRES -------------
    solde_tab = QWidget()
    solde_layout = QVBoxLayout(solde_tab)
    solde_layout.setContentsMargins(4, 8, 4, 8)
    solde_scroll = QScrollArea()
    solde_scroll.setWidgetResizable(True)
    solde_content = QWidget()
    solde_scroll.setWidget(solde_content)
    solde_content_layout = QVBoxLayout(solde_content)
    solde_content_layout.setSpacing(18)
    solde_content_layout.setContentsMargins(10, 15, 10, 12)
    solde_box = QGroupBox("Solde, CB & autres")
    solde_box_layout = QGridLayout(solde_box)
    solde_box_layout.setVerticalSpacing(13)
    solde_box_layout.setContentsMargins(20, 16, 20, 16)
    self.input_compte_client = QLineEdit()
    self.input_compte_client.setValidator(self.double_validator)
    self.input_cheques_hors = QLineEdit()
    self.input_cheques_hors.setValidator(self.double_validator)
    self.input_obypay = QLineEdit()
    self.input_obypay.setValidator(self.double_validator)
    self.input_boncadeau = QLineEdit()
    self.input_boncadeau.setValidator(self.double_validator)
    self.input_especes_hors = QLineEdit()
    self.input_especes_hors.setValidator(self.double_validator)
    solde = [
        ("Mise en compte client :", self.input_compte_client, 220),
        ("Chèques hors compte client :", self.input_cheques_hors, 220),
        ("Obypay :", self.input_obypay, 220),
        ("Bon cadeau :", self.input_boncadeau, 220),
        ("Espèces hors compte client :", self.input_especes_hors, 220),
    ]
    for row, (lab, field, width) in enumerate(solde):
        label = onglet_label(lab)
        label.setStyleSheet("font-size: 14px; font-weight: 600;")
        label.setFixedWidth(280)
        solde_box_layout.addWidget(label, row, 0)
        field.setMinimumWidth(140)
        field.setMaximumWidth(230)
        solde_box_layout.addWidget(field, row, 1)
    solde_content_layout.addWidget(solde_box)
    solde_content_layout.addStretch(1)
    solde_layout.addWidget(solde_scroll)
    self.tabs.addTab(solde_tab, "Solde & Autres")

    # --------------- ONGLET COMPTE CLIENT SOLDÉ ---------------
    compte_tab = QWidget()
    compte_layout = QVBoxLayout(compte_tab)
    compte_layout.setContentsMargins(4, 8, 4, 8)
    compte_scroll = QScrollArea()
    compte_scroll.setWidgetResizable(True)
    compte_content = QWidget()
    compte_scroll.setWidget(compte_content)
    compte_content_layout = QVBoxLayout(compte_content)
    compte_content_layout.setSpacing(18)
    compte_content_layout.setContentsMargins(10, 15, 10, 12)
    compte_box = QGroupBox("Compte client soldé (détail)")
    compte_box_layout = QGridLayout(compte_box)
    compte_box_layout.setVerticalSpacing(13)
    compte_box_layout.setContentsMargins(20, 16, 20, 16)
    self.input_cb = QLineEdit()
    self.input_cb.setValidator(self.double_validator)
    self.input_cheque = QLineEdit()
    self.input_cheque.setValidator(self.double_validator)
    self.input_especes = QLineEdit()
    self.input_especes.setValidator(self.double_validator)
    self.input_virement = QLineEdit()
    self.input_virement.setValidator(self.double_validator)
    self.input_nom_comptes = QLineEdit()
    compte = [
        ("CB :", self.input_cb, 140),
        ("Chèque :", self.input_cheque, 140),
        ("Espèces :", self.input_especes, 140),
        ("Virement :", self.input_virement, 140),
    ]
    for row, (lab, field, width) in enumerate(compte):
        label = onglet_label(lab)
        label.setStyleSheet("font-size: 14px; font-weight: 600;")
        label.setFixedWidth(280)
        compte_box_layout.addWidget(label, row, 0)
        field.setMinimumWidth(140)
        field.setMaximumWidth(230)
        compte_box_layout.addWidget(field, row, 1)
    label = onglet_label("Nom du ou des comptes soldés :")
    label.setStyleSheet("font-size: 14px; font-weight: 600;")
    label.setFixedWidth(280)
    compte_box_layout.addWidget(label, len(compte), 0)
    self.input_nom_comptes.setMinimumWidth(220)
    self.input_nom_comptes.setMaximumWidth(420)
    compte_box_layout.addWidget(self.input_nom_comptes, len(compte), 1)
    compte_content_layout.addWidget(compte_box)
    compte_content_layout.addStretch(1)
    compte_layout.addWidget(compte_scroll)
    self.tabs.addTab(compte_tab, "Compte client soldé")

    # --------------- ONGLET DEPOTS ---------------
    depot_tab = QWidget()
    depot_layout = QVBoxLayout(depot_tab)
    depot_layout.setContentsMargins(4, 8, 4, 8)
    depot_scroll = QScrollArea()
    depot_scroll.setWidgetResizable(True)
    depot_content = QWidget()
    depot_scroll.setWidget(depot_content)
    depot_content_layout = QVBoxLayout(depot_content)
    depot_content_layout.setSpacing(18)
    depot_content_layout.setContentsMargins(10, 15, 10, 12)
    depot_box = QGroupBox("Dépôts")
    depot_box_layout = QGridLayout(depot_box)
    depot_box_layout.setVerticalSpacing(13)
    depot_box_layout.setContentsMargins(20, 16, 20, 16)
    self.input_depot_especes = QLineEdit()
    self.input_depot_especes.setValidator(self.double_validator)
    self.input_depot_cheque = QLineEdit()
    self.input_depot_cheque.setValidator(self.double_validator)
    self.input_depot_tickets = QLineEdit()
    self.input_depot_tickets.setValidator(self.double_validator)
    depots = [
        ("Dépôt espèces à la banque :", self.input_depot_especes, 230),
        ("Dépôt chèque à la banque :", self.input_depot_cheque, 230),
        ("Dépôt ticket resto :", self.input_depot_tickets, 230),
    ]
    for row, (lab, field, width) in enumerate(depots):
        label = onglet_label(lab)
        label.setStyleSheet("font-size: 14px; font-weight: 600;")
        label.setFixedWidth(280)
        depot_box_layout.addWidget(label, row, 0)
        field.setMinimumWidth(140)
        field.setMaximumWidth(230)
        depot_box_layout.addWidget(field, row, 1)
    depot_content_layout.addWidget(depot_box)
    depot_content_layout.addStretch(1)
    depot_layout.addWidget(depot_scroll)
    self.tabs.addTab(depot_tab, "Dépôts")

    # --------------- ONGLET FACTURATION ---------------
    fact_tab = QWidget()
    fact_layout = QVBoxLayout(fact_tab)
    fact_layout.setContentsMargins(4, 8, 4, 8)
    fact_scroll = QScrollArea()
    fact_scroll.setWidgetResizable(True)
    fact_content = QWidget()
    fact_scroll.setWidget(fact_content)
    fact_content_layout = QVBoxLayout(fact_content)
    fact_content_layout.setSpacing(18)
    fact_content_layout.setContentsMargins(10, 15, 10, 12)
    self.input_facture_espece = QLineEdit()
    self.input_facture_espece.setValidator(self.double_validator)
    self.input_info_facture = QLineEdit()
    fact_box = QGroupBox("Facturation")
    fact_box_layout = QGridLayout(fact_box)
    fact_box_layout.setVerticalSpacing(13)
    fact_box_layout.setContentsMargins(20, 16, 20, 16)
    label1 = onglet_label("Facture payée en espèces :")
    label1.setStyleSheet("font-size: 14px; font-weight: 600;")
    label1.setFixedWidth(280)
    fact_box_layout.addWidget(label1, 0, 0)
    self.input_facture_espece.setMinimumWidth(140)
    self.input_facture_espece.setMaximumWidth(230)
    fact_box_layout.addWidget(self.input_facture_espece, 0, 1)
    label2 = onglet_label("Info facture :")
    label2.setStyleSheet("font-size: 14px; font-weight: 600;")
    label2.setFixedWidth(280)
    fact_box_layout.addWidget(label2, 1, 0)
    self.input_info_facture.setMinimumWidth(200)
    self.input_info_facture.setMaximumWidth(400)
    fact_box_layout.addWidget(self.input_info_facture, 1, 1)
    fact_content_layout.addWidget(fact_box)
    fact_content_layout.addStretch(1)
    fact_layout.addWidget(fact_scroll)
    self.tabs.addTab(fact_tab, "Facturation")

    layout.addSpacing(12)
    VALUE_WIDTH = 265
    res_row = QHBoxLayout()
    res_row.setSpacing(22)
    for label, attr in [
        ("Reste encaissement à solder :", "reste_encaissement_value"),
        ("Solde journalier :", "solde_jour_label"),
        ("ENVELOPPE DEPOT DU JOUR :", "enveloppe_jour_label"),
        ("TOTAL ENVELOPPE DEPOT :", "total_enveloppe_label"),
    ]:
        vbox = QVBoxLayout(); vbox.setSpacing(2)
        lbl = QLabel(label); lbl.setAlignment(Qt.AlignCenter)
        val = QLabel("0.00 €"); val.setFixedWidth(VALUE_WIDTH)
        val.setAlignment(Qt.AlignCenter); val.setStyleSheet("font-weight:bold")
        setattr(self, attr, val)
        vbox.addWidget(lbl); vbox.addWidget(val)
        res_row.addLayout(vbox)
    layout.addLayout(res_row)
    layout.addSpacing(16)
    btn_row = QHBoxLayout()
    self.btn_valider = QPushButton("✅ Valider et enregistrer")
    self.btn_annuler = QPushButton("⬅️ Retour menu")
    btn_row.addWidget(self.btn_valider)
    btn_row.addWidget(self.btn_annuler)
    btn_row.addStretch(1)
    layout.addLayout(btn_row)
    for field in [
        self.input_cheques_hors, self.input_especes_hors,
        self.input_depot_especes, self.input_depot_cheque
    ]:
        field.textChanged.connect(self.update_enveloppe_depot)
    for field in [
        self.input_total_ttc, self.input_cb_net, self.input_compte_client,
        self.input_cheques_hors, self.input_obypay, self.input_boncadeau,
        self.input_especes_hors, self.input_facture_espece
    ]:
        field.textChanged.connect(self.update_solde_journalier)
    apply_euro_mask(self)
    self.input_55.textChanged.connect(self.update_total_ttc)
    self.input_10.textChanged.connect(self.update_total_ttc)
    self.input_20.textChanged.connect(self.update_total_ttc)
    self.input_total_z_tpe.textChanged.connect(self.update_cb_net)
    self.input_tip.textChanged.connect(self.update_cb_net)
    self.input_caisse.textChanged.connect(self.update_cb_net)
    self.btn_valider.clicked.connect(self.on_valider)
    self.btn_annuler.clicked.connect(self.return_to_menu)

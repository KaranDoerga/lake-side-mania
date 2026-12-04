from pathlib import Path
import json

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import (
    QPixmap, QBrush, QPen, QColor, QAction, QPainter,
    QMouseEvent, QFont, QFontMetrics,
)
from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QGraphicsView,
    QGraphicsScene,
    QGraphicsPixmapItem,
    QGraphicsRectItem,
    QGraphicsItem,
    QGraphicsSimpleTextItem,
    QToolBar,
    QLabel,
    QPushButton,
    QFrame,
)
try:
    from db.database_functions import connectDatabase, disconnectDatabase
except Exception:
    try:
        from applicatie.db.database_functions import connectDatabase, disconnectDatabase
    except Exception:
        from ..db.database_functions import connectDatabase, disconnectDatabase


# ---------------------------------------------------------------------------
# Overlay modal – a plain QWidget child that sits on top of the MapWidget.
# No QDialog / no OS window; it is literally just a widget painted over the map.
# ---------------------------------------------------------------------------

class AttractionOverlay(QWidget):
    """
    A frameless overlay widget parented directly to the MapWidget.
    It covers the whole map with a semi-transparent dim layer and draws
    a centred card on top.  Because it is a child widget (not a top-level
    window) Qt never moves it off-screen.
    """

    def __init__(self, naam: str, wachttijd: int | None, parent: QWidget):
        super().__init__(parent)
        # stretch to fill the parent at all times
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAutoFillBackground(False)
        self._build_ui(naam, wachttijd)
        # make sure the overlay always fills its parent
        self.resize(parent.size())

    # ── dim the background ────────────────────────────────────────────────────

    def paintEvent(self, event):
        from PyQt6.QtGui import QPainter as _P
        p = _P(self)
        p.fillRect(self.rect(), QColor(0, 0, 0, 120))   # semi-transparent scrim
        p.end()

    # ── resize to keep covering the parent ────────────────────────────────────

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._centre_card()

    # ── build the card widget ─────────────────────────────────────────────────

    def _build_ui(self, naam: str, wachttijd: int | None):
        card = QFrame(self)
        card.setObjectName("card")
        card.setStyleSheet("""
            QFrame#card {
                background: #ffffff;
                border-radius: 14px;
                border: 1.5px solid #d0d8f0;
            }
        """)

        # title bar
        title_bar = QFrame(card)
        title_bar.setObjectName("titleBar")
        title_bar.setStyleSheet("""
            QFrame#titleBar {
                background: #1450b4;
                border-top-left-radius: 12px;
                border-top-right-radius: 12px;
            }
        """)
        title_bar.setFixedHeight(48)

        icon_lbl = QLabel("🎡", title_bar)
        icon_lbl.setStyleSheet("color:#fff; font-size:20px; background:transparent;")
        icon_lbl.setAlignment(Qt.AlignmentFlag.AlignVCenter)

        title_lbl = QLabel(naam or "Attractie", title_bar)
        title_lbl.setStyleSheet(
            "color:#ffffff; font-size:15px; font-weight:700; background:transparent;"
        )
        title_lbl.setAlignment(Qt.AlignmentFlag.AlignVCenter)

        tb_layout = QHBoxLayout(title_bar)
        tb_layout.setContentsMargins(16, 0, 16, 0)
        tb_layout.setSpacing(10)
        tb_layout.addWidget(icon_lbl)
        tb_layout.addWidget(title_lbl, 1)

        # body
        body = QFrame(card)
        body.setStyleSheet("background:transparent;")
        body_layout = QVBoxLayout(body)
        body_layout.setContentsMargins(20, 14, 20, 8)
        body_layout.setSpacing(10)

        name_lbl = QLabel(f"📍  Attractie: <b>{naam}</b>")
        name_lbl.setStyleSheet("color:#1a2a5a; font-size:13px; background:transparent;")
        body_layout.addWidget(name_lbl)

        if wachttijd is not None:
            color = (
                "#c0392b" if wachttijd >= 30
                else "#e67e22" if wachttijd >= 15
                else "#27ae60"
            )
            wait_lbl = QLabel(
                f"⏱  Wachttijd: <b style='color:{color};'>{wachttijd} min</b>"
            )
            wait_lbl.setStyleSheet(
                "color:#1a2a5a; font-size:13px; background:transparent;"
            )
            body_layout.addWidget(wait_lbl)
        else:
            unk = QLabel("⏱  Wachttijd: onbekend")
            unk.setStyleSheet("color:#1a2a5a; font-size:13px; background:transparent;")
            body_layout.addWidget(unk)

        # close button
        btn_close = QPushButton("Sluiten", card)
        btn_close.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_close.setStyleSheet("""
            QPushButton {
                background:#1450b4; color:#ffffff;
                border:none; border-radius:7px;
                padding:8px 24px; font-size:13px; font-weight:600;
            }
            QPushButton:hover   { background:#0f3d96; }
            QPushButton:pressed { background:#0a2d70; }
        """)
        btn_close.clicked.connect(self._close)

        btn_row = QHBoxLayout()
        btn_row.addStretch()
        btn_row.addWidget(btn_close)
        btn_row.setContentsMargins(0, 4, 0, 4)

        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(0, 0, 0, 16)
        card_layout.setSpacing(0)
        card_layout.addWidget(title_bar)
        card_layout.addWidget(body)
        card_layout.addLayout(btn_row)

        card.setFixedWidth(320)
        card.adjustSize()
        self._card = card
        self._centre_card()

    def _centre_card(self):
        if hasattr(self, '_card'):
            mx = (self.width()  - self._card.width())  // 2
            my = (self.height() - self._card.height()) // 2
            self._card.move(max(0, mx), max(0, my))

    def _close(self):
        self.hide()
        self.deleteLater()

    # clicking outside the card also closes the overlay
    def mousePressEvent(self, event):
        if not self._card.geometry().contains(event.pos()):
            self._close()
        else:
            super().mousePressEvent(event)


# ---------------------------------------------------------------------------
# MapView
# ---------------------------------------------------------------------------

class MapView(QGraphicsView):
    def __init__(self, scene, parent=None):
        super().__init__(scene, parent)
        self.setRenderHints(self.renderHints() | QPainter.RenderHint.Antialiasing)
        self._zoom = 0
        self.setDragMode(QGraphicsView.DragMode.ScrollHandDrag)
        self.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)

    def wheelEvent(self, event):
        delta = event.angleDelta().y()
        factor, inc = (1.25, 1) if delta > 0 else (0.8, -1)
        self._zoom += inc
        if self._zoom < -10:
            self._zoom = -10
            return
        if self._zoom > 30:
            self._zoom = 30
            return
        self.scale(factor, factor)


# ---------------------------------------------------------------------------
# MapWidget
# ---------------------------------------------------------------------------

class MapWidget(QWidget):
    HOTSPOT_RADIUS = 8

    def __init__(self, main_window=None, parent=None):
        super().__init__(parent)
        self.main_window = main_window
        self.image_path = (
            Path(__file__).resolve().parent.parent / 'images' / 'plattegrond.png'
        )
        self.scene = QGraphicsScene(self)
        self.view = MapView(self.scene, self)

        self.pixmap_item = None
        self.attractie_items = []   # [(QGraphicsRectItem, data_dict), ...]
        self._bus_items = []        # scene items belonging to the bus marker

        self._load_image()

        toolbar = QToolBar()
        for label, slot in [
            ('Zoom in',  lambda: self.view.scale(1.25, 1.25)),
            ('Zoom out', lambda: self.view.scale(0.8, 0.8)),
            ('Reset',    self.reset_view),
        ]:
            act = QAction(label, self)
            act.triggered.connect(slot)
            toolbar.addAction(act)

        layout = QVBoxLayout()
        layout.addWidget(toolbar)
        layout.addWidget(self.view)
        self.setLayout(layout)

        self.view.viewport().installEventFilter(self)
        QTimer.singleShot(0, self._cover_image)

        try:
            self.load_attracties_from_db()
        except Exception:
            pass

        try:
            self.load_bus_from_db()
        except Exception:
            pass

    # ── image helpers ─────────────────────────────────────────────────────────

    def _load_image(self):
        if not self.image_path.exists():
            self.scene.addText('Map image not found: ' + str(self.image_path))
            return
        pix = QPixmap(str(self.image_path))
        self.pixmap_item = QGraphicsPixmapItem(pix)
        self.scene.addItem(self.pixmap_item)
        self.scene.setSceneRect(self.pixmap_item.boundingRect())
        self.view.fitInView(self.scene.sceneRect(), Qt.AspectRatioMode.KeepAspectRatio)

    def _cover_image(self):
        if not self.pixmap_item:
            return
        img_rect = self.pixmap_item.boundingRect()
        vp = self.view.viewport().size()
        if vp.width() <= 0 or vp.height() <= 0:
            return
        factor = max(vp.width() / img_rect.width(), vp.height() / img_rect.height())
        self.view.resetTransform()
        self.view.scale(factor, factor)
        self.view.centerOn(img_rect.center())

    def resizeEvent(self, event):
        super().resizeEvent(event)
        QTimer.singleShot(0, self._cover_image)
        # keep any open overlay filling the widget
        for child in self.findChildren(AttractionOverlay):
            child.resize(self.size())

    def reset_view(self):
        self._cover_image()

    # ── event filter ─────────────────────────────────────────────────────────

    def eventFilter(self, source, event):
        from PyQt6.QtCore import QEvent
        if source is self.view.viewport() and isinstance(event, QMouseEvent):
            if (
                event.type() == QEvent.Type.MouseButtonPress
                and event.button() == Qt.MouseButton.LeftButton
            ):
                pos = event.position()
                scene_pos = self.view.mapToScene(int(pos.x()), int(pos.y()))
                for it in self.scene.items(scene_pos):
                    if isinstance(it, QGraphicsRectItem) and it.data(0) == 'attractie':
                        self._hotspot_clicked(it)
                        return True
        return super().eventFilter(source, event)

    # ── marker helpers ────────────────────────────────────────────────────────

    def _add_attractie_marker(
        self,
        attractie_id: int,
        x: float,
        y: float,
        label: str,
        wachttijd: int | None = None,
        r: float = None,
    ):
        """White rectangle marker with bold dark-blue text, sized to the label."""
        if r is None:
            r = max(10, self.HOTSPOT_RADIUS + 4)

        label_text = label or ''
        if wachttijd is not None:
            label_text = f"{label_text}\n{wachttijd} min"

        font = QFont()
        font.setPointSize(max(8, int(r * 0.55)))
        font.setBold(True)

        fm = QFontMetrics(font)
        lines = label_text.split('\n')
        text_w = max(fm.horizontalAdvance(ln) for ln in lines)
        text_h = fm.height() * len(lines)

        px, py = max(6, int(r * 0.4)), max(4, int(r * 0.3))
        rw, rh = text_w + px * 2, text_h + py * 2

        rect_item = QGraphicsRectItem(x - rw / 2, y - rh / 2, rw, rh)
        rect_item.setBrush(QBrush(QColor(255, 255, 255, 230)))
        rect_item.setPen(QPen(QColor(20, 80, 180), max(1, int(r * 0.08))))
        rect_item.setZValue(10)
        rect_item.setData(0, 'attractie')
        rect_item.setData(1, {'id': attractie_id, 'label': label, 'wachttijd': wachttijd})
        rect_item.setToolTip(label)
        self.scene.addItem(rect_item)
        try:
            rect_item.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsSelectable, False)
        except Exception:
            pass

        self.attractie_items.append(
            (rect_item, {'x': x, 'y': y, 'label': label,
                         'id': attractie_id, 'wachttijd': wachttijd})
        )

        if label_text:
            txt = QGraphicsSimpleTextItem(label_text)
            txt.setFont(font)
            txt.setBrush(QBrush(QColor(20, 40, 100)))
            txt.setZValue(11)
            br = txt.boundingRect()
            txt.setPos(x - br.width() / 2, y - br.height() / 2)
            self.scene.addItem(txt)
            self.attractie_items[-1][0].setData(2, txt)

    def _add_bus_marker(
        self,
        x: float,
        y: float,
        trein_naam: str,
        attractie_naam: str,
        r: float,
    ):
        """Amber rectangle marker floating above the current bus location."""
        label_text = f"🚌 {trein_naam}\n@ {attractie_naam}"

        font = QFont()
        font.setPointSize(max(8, int(r * 0.55)))
        font.setBold(True)

        fm = QFontMetrics(font)
        lines = label_text.split('\n')
        text_w = max(fm.horizontalAdvance(ln) for ln in lines)
        text_h = fm.height() * len(lines)

        px, py = max(8, int(r * 0.5)), max(6, int(r * 0.35))
        rw, rh = text_w + px * 2, text_h + py * 2

        # place the bus marker directly above the attraction marker
        top = y - rh / 2 - rh - 6

        rect_item = QGraphicsRectItem(x - rw / 2, top, rw, rh)
        rect_item.setBrush(QBrush(QColor(255, 200, 30, 240)))       # amber
        rect_item.setPen(QPen(QColor(180, 110, 0), max(2, int(r * 0.1))))
        rect_item.setZValue(20)
        rect_item.setData(0, 'bus')
        self.scene.addItem(rect_item)
        self._bus_items.append(rect_item)

        txt = QGraphicsSimpleTextItem(label_text)
        txt.setFont(font)
        txt.setBrush(QBrush(QColor(80, 40, 0)))
        txt.setZValue(21)
        br = txt.boundingRect()
        txt.setPos(x - br.width() / 2, top + (rh - br.height()) / 2)
        self.scene.addItem(txt)
        self._bus_items.append(txt)

    # ── click handler ─────────────────────────────────────────────────────────

    def _hotspot_clicked(self, item: QGraphicsRectItem):
        """Show an in-app overlay (child widget) centred over the MapWidget."""
        data = item.data(1)
        if not isinstance(data, dict):
            return
        naam      = data.get('label', '')
        wachttijd = data.get('wachttijd')

        overlay = AttractionOverlay(naam, wachttijd, parent=self)
        overlay.resize(self.size())   # fill the whole MapWidget
        overlay.show()
        overlay.raise_()

    # ── coordinate mapper (shared between both DB loaders) ────────────────────

    def _db_coordinate_mapper(self, rows):
        """Return mapping parameters derived from the full attractie row set."""
        xs = [float(r[2]) for r in rows if r[2] is not None]
        ys = [float(r[3]) for r in rows if r[3] is not None]
        if not xs or not ys or not self.pixmap_item:
            return None

        calib_path = (
            Path(__file__).resolve().parent.parent / 'db' / 'map_calibration.json'
        )
        if calib_path.exists():
            try:
                with open(calib_path, 'r', encoding='utf-8') as f:
                    c = json.load(f)
                min_db_x = float(c.get('min_db_x', min(xs)))
                max_db_x = float(c.get('max_db_x', max(xs)))
                min_db_y = float(c.get('min_db_y', min(ys)))
                max_db_y = float(c.get('max_db_y', max(ys)))
            except Exception:
                min_db_x, max_db_x = min(xs), max(xs)
                min_db_y, max_db_y = min(ys), max(ys)
        else:
            min_db_x, max_db_x = min(xs), max(xs)
            min_db_y, max_db_y = min(ys), max(ys)

        img_rect = self.pixmap_item.boundingRect()
        img_w, img_h = img_rect.width(), img_rect.height()

        db_span_x = max_db_x - min_db_x if max_db_x > min_db_x else 1.0
        db_span_y = max_db_y - min_db_y if max_db_y > min_db_y else 1.0

        frac  = 0.8
        scale = min((img_w * frac) / db_span_x, (img_h * frac) / db_span_y)
        offset_x = (img_w - db_span_x * scale) / 2.0
        offset_y = (img_h - db_span_y * scale) / 2.0
        marker_r = max(12, min(img_w, img_h) * 0.035)

        return scale, offset_x, offset_y, min_db_x, min_db_y, img_w, img_h, marker_r

    # ── DB loaders ────────────────────────────────────────────────────────────

    def load_attracties_from_db(self):
        db = None
        try:
            db = connectDatabase()
        except Exception:
            return
        if db is None:
            return

        cur = db.connection().cursor()
        cur.execute("SELECT id, naam, x, y, wachttijd_minuten FROM attractie")
        rows = cur.fetchall()
        try:
            disconnectDatabase(db)
        except Exception:
            pass

        if not rows:
            return

        mapping = self._db_coordinate_mapper(rows)
        if mapping is None:
            return
        scale, offset_x, offset_y, min_db_x, min_db_y, img_w, img_h, marker_r = mapping

        for aid, naam, x, y, wachttijd in rows:
            try:
                fx = (float(x) - min_db_x) * scale + offset_x
                fy = (float(y) - min_db_y) * scale + offset_y
            except Exception:
                continue
            fx = max(0, min(fx, img_w))
            fy = max(0, min(fy, img_h))
            self._add_attractie_marker(aid, fx, fy, naam, wachttijd, r=marker_r)

    def load_bus_from_db(self):
        """Query the trein table and place an amber marker at the bus's current stop."""
        db = None
        try:
            db = connectDatabase()
        except Exception:
            return
        if db is None:
            return

        cur = db.connection().cursor()

        cur.execute("""
            SELECT t.naam      AS trein_naam,
                   a.naam      AS attractie_naam,
                   a.x,
                   a.y
            FROM   trein t
            JOIN   attractie a ON a.id = t.huidige_attractie_id
            WHERE  t.huidige_attractie_id IS NOT NULL
        """)
        bus_rows = cur.fetchall()

        # reuse the full attractie set for the coordinate mapping
        cur.execute("SELECT id, naam, x, y, wachttijd_minuten FROM attractie")
        attractie_rows = cur.fetchall()

        try:
            disconnectDatabase(db)
        except Exception:
            pass

        if not bus_rows or not attractie_rows:
            return

        mapping = self._db_coordinate_mapper(attractie_rows)
        if mapping is None:
            return
        scale, offset_x, offset_y, min_db_x, min_db_y, img_w, img_h, marker_r = mapping

        # remove stale bus markers
        for item in self._bus_items:
            self.scene.removeItem(item)
        self._bus_items.clear()

        for trein_naam, attractie_naam, x, y in bus_rows:
            try:
                fx = (float(x) - min_db_x) * scale + offset_x
                fy = (float(y) - min_db_y) * scale + offset_y
            except Exception:
                continue
            fx = max(0, min(fx, img_w))
            fy = max(0, min(fy, img_h))
            self._add_bus_marker(fx, fy, trein_naam, attractie_naam, r=marker_r)

    # hotspot save/load and ad-hoc placement have been removed for the public app.
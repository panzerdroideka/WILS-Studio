import sys
from pathlib import Path

from PyQt6.QtWidgets import (
    QApplication,
    QWidget,
    QPushButton,
    QFileDialog,
    QLabel,
    QVBoxLayout,
    QHBoxLayout,
    QGroupBox,
    QProgressBar,
    QScrollArea,
    QComboBox,
    QLineEdit,
)
from PyQt6.QtGui import QPixmap, QDesktopServices
from PyQt6.QtCore import Qt, QUrl

from PIL import Image

from analyzer import analyze_image
from crop_estimator import analyze_crop
from quality_estimator import analyze_quality
from exporter import (
    get_available_profiles,
    export_profile,
    export_all_profiles,
)
from media_tagger import embed_cover_in_media


class WILSStudio(QWidget):

    def __init__(self):
        super().__init__()

        self.setWindowTitle("WILS Image Preparation Studio")

        avail = (
            self.screen().availableGeometry()
            if self.screen()
            else QApplication.primaryScreen().availableGeometry()
        )
        init_w = min(1100, int(avail.width() * 0.85))
        init_h = min(850, int(avail.height() * 0.85))
        self.setMaximumSize(avail.width(), avail.height())
        self.resize(init_w, init_h)

        self.current_pixmap = None
        self.current_file_path = None
        self.current_media_path = None
        self.current_cover_image_path = None
        self.default_output_dir = Path.home() / "Bilder" / "WILS-Studio-Eksport"

        self.button = QPushButton("Velg bilde")
        self.button.clicked.connect(self.select_image)

        # ------------------------
        # BESTE MATCH
        # ------------------------

        self.best_match = QLabel("Ingen fil valgt.")
        self.best_match.setWordWrap(True)

        best_group = QGroupBox("BESTE MATCH")
        best_layout = QVBoxLayout()
        best_layout.addWidget(self.best_match)
        best_group.setLayout(best_layout)

        # ------------------------
        # PROFILER
        # ------------------------

        self.profile_labels = []
        self.profile_bars = []

        profile_group = QGroupBox("PROFILER")
        profile_layout = QVBoxLayout()

        for _ in range(4):
            label = QLabel("-")
            bar = QProgressBar()
            bar.setRange(0, 100)

            self.profile_labels.append(label)
            self.profile_bars.append(bar)

            profile_layout.addWidget(label)
            profile_layout.addWidget(bar)

        profile_group.setLayout(profile_layout)

        # ------------------------
        # CROP ESTIMAT
        # ------------------------

        self.crop_labels = []

        crop_group = QGroupBox("CROP ESTIMAT")
        crop_layout = QVBoxLayout()

        for _ in range(4):
            label = QLabel("-")
            self.crop_labels.append(label)
            crop_layout.addWidget(label)

        crop_group.setLayout(crop_layout)

        # ------------------------
        # QUALITY ESTIMAT
        # ------------------------

        self.quality_labels = []

        quality_group = QGroupBox("QUALITY ESTIMAT")
        quality_layout = QVBoxLayout()

        for _ in range(4):
            label = QLabel("-")
            self.quality_labels.append(label)
            quality_layout.addWidget(label)

        quality_group.setLayout(quality_layout)

        # ------------------------
        # TEKNISKE DATA
        # ------------------------

        self.details = QLabel("Ingen fil valgt.")
        self.details.setWordWrap(True)

        details_group = QGroupBox("TEKNISKE DATA")
        details_layout = QVBoxLayout()
        details_layout.addWidget(self.details)
        details_group.setLayout(details_layout)

        # ------------------------
        # EKSPORT
        # ------------------------

        export_group = QGroupBox("EKSPORT")
        export_layout = QVBoxLayout()

        dir_row = QHBoxLayout()
        self.output_dir_input = QLineEdit(str(self.default_output_dir))
        self.output_dir_input.setPlaceholderText("Velg output-mappe...")

        self.browse_dir_btn = QPushButton("Velg mappe")
        self.browse_dir_btn.clicked.connect(self.select_output_dir)

        self.open_dir_btn = QPushButton("Åpne mappe")
        self.open_dir_btn.clicked.connect(self.open_output_dir)

        dir_row.addWidget(self.output_dir_input)
        dir_row.addWidget(self.browse_dir_btn)
        dir_row.addWidget(self.open_dir_btn)

        self.profile_combo = QComboBox()
        self.profile_combo.addItems(get_available_profiles())

        export_btn_row = QHBoxLayout()
        self.export_selected_btn = QPushButton("Eksporter valgt profil")
        self.export_selected_btn.clicked.connect(self.export_selected_profile)

        self.export_all_btn = QPushButton("Eksporter alle profiler")
        self.export_all_btn.clicked.connect(self.export_all_selected_profiles)

        export_btn_row.addWidget(self.export_selected_btn)
        export_btn_row.addWidget(self.export_all_btn)

        self.export_status = QLabel("Ingen eksport utført ennå.")
        self.export_status.setWordWrap(True)

        export_layout.addLayout(dir_row)
        export_layout.addWidget(self.profile_combo)
        export_layout.addLayout(export_btn_row)
        export_layout.addWidget(self.export_status)
        export_group.setLayout(export_layout)

        # ------------------------
        # LEGG INN COVER I MP3 / MP4
        # ------------------------

        tag_group = QGroupBox("LEGG INN COVER I MP3 / MP4")
        tag_layout = QVBoxLayout()

        media_row = QHBoxLayout()
        self.media_file_input = QLineEdit()
        self.media_file_input.setPlaceholderText("Velg .mp3 eller .mp4 fil...")
        self.select_media_btn = QPushButton("Velg MP3/MP4")
        self.select_media_btn.clicked.connect(self.select_media_file)
        media_row.addWidget(self.media_file_input)
        media_row.addWidget(self.select_media_btn)

        cover_row = QHBoxLayout()
        self.cover_file_input = QLineEdit()
        self.cover_file_input.setPlaceholderText("Velg coverbilde (.png / .jpg)...")
        self.select_cover_btn = QPushButton("Velg coverbilde")
        self.select_cover_btn.clicked.connect(self.select_cover_file)
        self.use_loaded_img_btn = QPushButton("Bruk valgt bilde")
        self.use_loaded_img_btn.clicked.connect(self.use_current_studio_image)
        cover_row.addWidget(self.cover_file_input)
        cover_row.addWidget(self.select_cover_btn)
        cover_row.addWidget(self.use_loaded_img_btn)

        self.embed_cover_btn = QPushButton("Legg inn album art i fil")
        self.embed_cover_btn.clicked.connect(self.embed_cover_action)

        self.tag_status = QLabel("Ingen mediefil valgt for tagging.")
        self.tag_status.setWordWrap(True)

        tag_layout.addLayout(media_row)
        tag_layout.addLayout(cover_row)
        tag_layout.addWidget(self.embed_cover_btn)
        tag_layout.addWidget(self.tag_status)
        tag_group.setLayout(tag_layout)

        # ------------------------
        # FORHÅNDSVISNING
        # ------------------------

        self.preview_title = QLabel("")
        self.preview_title.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.preview = QLabel("")
        self.preview.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # ------------------------
        # LAYOUT & SCROLL
        # ------------------------

        layout = QVBoxLayout()
        layout.addWidget(self.button)
        layout.addWidget(best_group)
        layout.addWidget(profile_group)
        layout.addWidget(crop_group)
        layout.addWidget(quality_group)
        layout.addWidget(details_group)
        layout.addWidget(export_group)
        layout.addWidget(tag_group)
        layout.addWidget(self.preview_title)
        layout.addWidget(self.preview)

        content_widget = QWidget()
        content_widget.setLayout(layout)

        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setWidget(content_widget)

        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(0, 0, 0, 0)
        outer_layout.addWidget(scroll_area)

    def resizeEvent(self, event):
        super().resizeEvent(event)

        if self.current_pixmap:
            self.update_preview()

    def update_preview(self):
        if not self.current_pixmap or self.current_pixmap.isNull():
            return

        avail = (
            self.screen().availableGeometry()
            if self.screen()
            else QApplication.primaryScreen().availableGeometry()
        )
        max_w = max(200, min(self.width() - 90, int(avail.width() * 0.8)))
        max_h = max(160, min(int(self.height() * 0.40), int(avail.height() * 0.40)))

        scaled = self.current_pixmap.scaled(
            max_w,
            max_h,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )

        self.preview.setPixmap(scaled)

    def select_output_dir(self):
        current = self.output_dir_input.text().strip() or str(self.default_output_dir)
        chosen_dir = QFileDialog.getExistingDirectory(
            self,
            "Velg output-mappe for eksport",
            current,
        )
        if chosen_dir:
            self.output_dir_input.setText(chosen_dir)

    def get_output_dir(self) -> Path:
        raw = self.output_dir_input.text().strip()
        out_dir = Path(raw) if raw else self.default_output_dir
        out_dir.mkdir(parents=True, exist_ok=True)
        return out_dir

    def open_output_dir(self):
        try:
            out_dir = self.get_output_dir()
            opened = QDesktopServices.openUrl(QUrl.fromLocalFile(str(out_dir)))
            if not opened:
                self.export_status.setText(
                    f"Kunne ikke åpne mappe automatisk:\n{out_dir}"
                )
        except Exception as error:
            self.export_status.setText(f"Feil ved åpning av mappe:\n{error}")

    def export_selected_profile(self):
        if not self.current_file_path:
            self.export_status.setText("Velg et bilde først før du eksporterer.")
            return

        profile_name = self.profile_combo.currentText()
        try:
            output_path = export_profile(
                self.current_file_path,
                profile_name,
                output_dir=self.get_output_dir(),
            )
            self.export_status.setText(f"Eksportert ({profile_name}):\n{output_path}")
        except Exception as error:
            self.export_status.setText(f"Feil under eksport:\n{error}")

    def export_all_selected_profiles(self):
        if not self.current_file_path:
            self.export_status.setText("Velg et bilde først før du eksporterer.")
            return

        try:
            exported = export_all_profiles(
                self.current_file_path,
                output_dir=self.get_output_dir(),
            )
            lines = [f"{name}: {path.name}" for name, path in exported.items()]
            self.export_status.setText(
                "Eksporterte alle profiler:\n" + "\n".join(lines)
            )
        except Exception as error:
            self.export_status.setText(f"Feil under eksport:\n{error}")

    def select_media_file(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Velg MP3- eller MP4-fil",
            str(Path.home()),
            "Mediefiler (*.mp3 *.mp4);;MP3 (*.mp3);;MP4 (*.mp4)",
        )
        if file_path:
            self.current_media_path = file_path
            self.media_file_input.setText(file_path)
            self.tag_status.setText(
                "Mediefil valgt. Velg coverbilde og trykk 'Legg inn album art i fil'."
            )

    def select_cover_file(self):
        default_dir = str(self.get_output_dir())
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Velg coverbilde",
            default_dir,
            "Bilder (*.png *.jpg *.jpeg)",
        )
        if file_path:
            self.current_cover_image_path = file_path
            self.cover_file_input.setText(file_path)

    def use_current_studio_image(self):
        if not self.current_file_path:
            self.tag_status.setText("Ingen bilde er valgt i studioet ennå.")
            return
        self.current_cover_image_path = self.current_file_path
        self.cover_file_input.setText(self.current_file_path)
        self.tag_status.setText(
            f"Bruker bilde fra studio:\n{Path(self.current_file_path).name}"
        )

    def embed_cover_action(self):
        media_path = self.media_file_input.text().strip()
        cover_path = self.cover_file_input.text().strip()

        if not media_path:
            self.tag_status.setText("Velg en .mp3- eller .mp4-fil først.")
            return
        if not cover_path:
            self.tag_status.setText("Velg et coverbilde (.png eller .jpg) først.")
            return

        try:
            updated = embed_cover_in_media(media_path, cover_path)
            self.tag_status.setText(
                f"Album art lagt inn:\nFil: {updated.name}\nCover: {Path(cover_path).name}"
            )
        except Exception as error:
            self.tag_status.setText(f"Feil ved innlegging av album art:\n{error}")

    def select_image(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Velg bildefil",
            str(Path.home()),
            "Bilder (*.png *.jpg *.jpeg *.webp *.bmp *.tif *.tiff)",
        )

        if not file_path:
            return

        self.current_file_path = file_path
        self.export_status.setText("Klar for eksport.")

        try:
            with Image.open(file_path) as img:
                width, height = img.size

            aspect = width / height

            if height > width:
                orientation = "Vertikal"
            elif width > height:
                orientation = "Horisontal"
            else:
                orientation = "Kvadratisk"

            best, rankings = analyze_image(width, height)
            crop_data = analyze_crop(width, height)
            quality_data = analyze_quality(width, height)

            self.best_match.setText(
                f"""
Profil: {best['name']}

Score: {best['score']}/100

Status: {best['status']}

Anbefalt mål:
{best['target']}
"""
            )

            for index, item in enumerate(rankings[:4]):
                self.profile_labels[index].setText(item["name"])
                self.profile_bars[index].setValue(item["score"])

            for index, item in enumerate(crop_data[:4]):
                self.crop_labels[index].setText(
                    f"{item['name']}  |  "
                    f"{item['status']}  |  "
                    f"{item['crop']} %"
                )

            for index, item in enumerate(quality_data[:4]):
                self.quality_labels[index].setText(
                    f"{item['name']} | "
                    f"{item['status']} | "
                    f"Factor {item['factor']}"
                )

            self.details.setText(
                f"""
Fil:
{Path(file_path).name}

Oppløsning:
{width} × {height}

Orientering:
{orientation}

Aspect ratio:
{aspect:.4f}
"""
            )

            self.current_pixmap = QPixmap(file_path)
            self.preview_title.setText("FORHÅNDSVISNING")
            self.update_preview()

        except Exception as error:
            self.details.setText(f"Feil under analyse:\n{error}")


if __name__ == "__main__":
    app = QApplication(sys.argv)

    window = WILSStudio()
    window.show()

    sys.exit(app.exec())

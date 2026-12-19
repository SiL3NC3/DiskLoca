import sys, hashlib, threading, os
from pathlib import Path
from PySide6.QtCore import QThread, Signal, QAbstractTableModel, Qt, QModelIndex
from PySide6.QtWidgets import QApplication,QMainWindow,QWidget,QVBoxLayout,QHBoxLayout,QComboBox,QPushButton,QLineEdit,QTableView,QLabel,QFileDialog,QMessageBox
from .core import scan,Catalog
from .devices import devices

class Worker(QThread):
    done=Signal(object); failed=Signal(str); progress=Signal(int)
    def __init__(self,fn): super().__init__(); self.fn=fn; self.stop=threading.Event()
    def run(self):
        try: self.done.emit(self.fn(self.stop,self.progress.emit))
        except Exception as e: self.failed.emit(str(e))

class Model(QAbstractTableModel):
    def __init__(self): super().__init__(); self.rows=[]
    def rowCount(self,parent=QModelIndex()): return 0 if parent.isValid() else len(self.rows)
    def columnCount(self,parent=QModelIndex()): return 3
    def data(self,index,role=Qt.DisplayRole):
        if role==Qt.DisplayRole and index.isValid():
            p,s,t,d=self.rows[index.row()]; return (p,'Ordner' if d else str(s), 'Ordner' if d else 'Datei')[index.column()]
    def headerData(self,i,orientation,role=Qt.DisplayRole):
        if role==Qt.DisplayRole and orientation==Qt.Horizontal: return ('Pfad','Bytes','Typ')[i]
    def replace(self,rows): self.beginResetModel(); self.rows=rows; self.endResetModel()

class Window(QMainWindow):
    def __init__(self):
        super().__init__(); self.setWindowTitle('DiskLoca 0.1.0'); self.resize(1050,650); self.worker=None
        self.home=Path(os.environ.get('XDG_DATA_HOME',Path.home()/'.local/share'))/'diskloca/catalogs'; self.home.mkdir(parents=True,exist_ok=True)
        w=QWidget(); self.setCentralWidget(w); l=QVBoxLayout(w); bar=QHBoxLayout(); l.addLayout(bar)
        self.disks=QComboBox(); bar.addWidget(self.disks,1)
        self.refresh=QPushButton('Datenträger laden'); self.refresh.clicked.connect(self.load); bar.addWidget(self.refresh)
        self.start=QPushButton('Indizieren'); self.start.clicked.connect(self.index); bar.addWidget(self.start)
        self.cancel=QPushButton('Abbrechen'); self.cancel.clicked.connect(lambda:self.worker and self.worker.stop.set()); bar.addWidget(self.cancel)
        b=QHBoxLayout(); l.addLayout(b); self.query=QLineEdit(); self.query.setPlaceholderText('Offline-Suche über alle Kataloge'); self.query.returnPressed.connect(self.search); b.addWidget(self.query,1)
        self.find=QPushButton('Suchen'); self.find.clicked.connect(self.search); b.addWidget(self.find)
        self.importer=QPushButton('Katalog importieren'); self.importer.clicked.connect(self.import_catalog); b.addWidget(self.importer)
        self.table=QTableView(); self.model=Model(); self.table.setModel(self.model); self.table.horizontalHeader().setStretchLastSection(True); self.table.setColumnWidth(0,700); l.addWidget(self.table)
        self.status=QLabel(); l.addWidget(self.status); self.load()
    def load(self):
        self.disks.clear()
        try:
            for d in devices(): self.disks.addItem(f"{d['path']} – {d.get('model') or ''} – {d['size']/1e9:.1f} GB",d)
        except Exception as e: self.status.setText(str(e))
    def launch(self,fn,done):
        if self.worker and self.worker.isRunning(): return
        self.worker=Worker(fn); self.worker.done.connect(done); self.worker.failed.connect(self.status.setText); self.worker.progress.connect(lambda n:self.status.setText(f'{n:,} Einträge')); self.worker.start()
    def index(self):
        d=self.disks.currentData()
        if not d or not d['roots']: self.status.setText('Keine eingehängten Partitionen'); return
        def uuids(n): return ([n['uuid']] if n.get('uuid') else [])+[u for c in n.get('children',[]) for u in uuids(c)]
        identity=d.get('wwn') or d.get('serial') or '|'.join(sorted(uuids(d)))
        if not identity: self.status.setText('Keine stabile Datenträger-ID'); return
        target=self.home/(hashlib.sha256(identity.encode()).hexdigest()[:24]+'.dlc')
        self.launch(lambda stop,p:scan(d['roots'],target,d,stop.is_set,p),lambda r:self.status.setText(f'{r[0]:,} Einträge, {r[1]} Fehler, {r[2]:.2f}s, {r[0]/max(r[2],.001):,.0f}/s'))
    def search(self):
        q=self.query.text(); paths=list(self.home.glob('*.dlc'))
        def work(stop,p):
            rows=[]
            for path in paths:
                with Catalog(path) as c:
                    for i in range(c.count):
                        if stop.is_set(): return rows
                        r=c.row(i)
                        if q.casefold() in r[0].casefold(): rows.append(r)
                        if len(rows)>=10000: return rows
            return rows
        def done(rows): self.model.replace(rows); self.status.setText(f'{len(rows):,} Treffer (max. 10.000)')
        self.launch(work,done)
    def import_catalog(self):
        p,_=QFileDialog.getOpenFileName(self,'Katalog','','DiskLoca (*.dlc)')
        if p:
            try:
                import shutil
                with Catalog(p): pass
                dest=self.home/Path(p).name
                if dest.exists(): raise ValueError('Katalogname existiert bereits')
                shutil.copy2(p,dest); self.status.setText('Katalog importiert')
            except Exception as e: self.status.setText(str(e))
    def closeEvent(self,event):
        if self.worker and self.worker.isRunning(): self.worker.stop.set(); self.worker.wait()
        event.accept()

app=QApplication(sys.argv); app.setStyle('Fusion'); app.setStyleSheet('QWidget { background: #25272b; color: #e6e6e6; } QLineEdit,QComboBox,QTableView { background: #191b1e; } QPushButton { padding: 6px; border: 1px solid #555; } QHeaderView::section { background: #35383d; padding: 5px; }'); window=Window(); window.show(); sys.exit(app.exec())

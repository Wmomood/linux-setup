from pathlib import Path
import os, sys, subprocess, shutil, tomllib, datetime, tempfile, shlex
from textual.app import App, ComposeResult
from textual.widgets import Header, Footer, Checkbox, Button, Static, RichLog, Select
from textual.containers import VerticalScroll, Horizontal
from textual import work
ROOT=Path(__file__).resolve().parent
HOME=Path.home()
GROUPS=tomllib.loads((ROOT/'packages/groups.toml').read_text())
ITEMS=[('base','基礎工具','Base tools'),('cli','CLI 與 Yazi','CLI and Yazi'),('desktop','Hyprland + Noctalia','Hyprland + Noctalia'),('rime','Fcitx5 RIME 與個人詞庫','Fcitx5 RIME and personal data'),('shell','Oh My Zsh / Powerlevel10k','Oh My Zsh / Powerlevel10k'),('dots','GNU Stow 個人設定','GNU Stow personal configs'),('zen','Zen Browser (Flatpak)','Zen Browser (Flatpak)'),('gpu','RTX 5060 Ti 驅動 / RPM Fusion','RTX 5060 Ti driver / RPM Fusion'),('dev','開發工具','Development tools'),('autostart','桌面自動啟動（先啟動 Hyprland 一次）','Desktop autostart (launch Hyprland once first)'),('chsh','切換預設 Zsh','Set login shell to Zsh'),('sddm','安裝 SDDM（不啟用）','Install SDDM (not enabled)'),('greetd','安裝 greetd + tuigreet（不啟用）','Install greetd + tuigreet (not enabled)')]
class Setup(App):
 CSS='''Screen {layout: vertical;} #options {height: 1fr; border: round $accent;} #log {height: 12; border: round $primary;} Button {margin: 0 1;}'''
 BINDINGS=[('q','quit','Quit')]
 def compose(self):
  yield Header()
  yield Select([('繁體中文','zh'),('English','en')],value='zh',allow_blank=False,id='lang')
  yield Static('Linux Setup | Fedora | RTX 5060 Ti',id='heading')
  with VerticalScroll(id='options'):
   for i,(key,zh,en) in enumerate(ITEMS): yield Checkbox(zh,value=i<8,id=key)
  with Horizontal():
   yield Button('預覽 / Preview',id='preview');yield Button('執行 / Apply',id='apply',variant='success');yield Button('退出 / Quit',id='exit')
  yield RichLog(id='log',markup=False,wrap=True)
  yield Footer()
 def on_select_changed(self,event):
  if event.select.id=='lang':
   for key,zh,en in ITEMS: self.query_one('#'+key,Checkbox).label=zh if event.value=='zh' else en
 def log(self,s): self.call_from_thread(self.query_one('#log',RichLog).write,str(s))
 def on_button_pressed(self,event):
  if event.button.id=='exit': self.exit();return
  selected=[k for k,_,_ in ITEMS if self.query_one('#'+k,Checkbox).value]
  if event.button.id=='preview':
   self.query_one('#log',RichLog).write('Selected / 已選： '+', '.join(selected)+'\n'+ '\n'.join(k+': '+ ' '.join(GROUPS[k]) for k in selected if k in GROUPS)+'\nApply will run sudo commands and back up replaced configs. / 執行將使用 sudo 並備份設定。');return
  event.button.disabled=True;self.execute(selected)
 @work(thread=True,exclusive=True)
 def execute(self,selected):
  def run(*args):
   self.log('$ '+shlex.join(map(str,args)))
   # Suspend UI for password prompts and native command output.
   def foreground():
    with self.suspend(): return subprocess.run(list(map(str,args)),check=True)
   self.call_from_thread(foreground)
  def install(pkgs): run('sudo','dnf','install','-y',*pkgs)
  def clone(url,dest):
   if dest.exists():
    if not (dest/'.git').exists(): raise RuntimeError(f'Existing non-Git directory: {dest}')
    self.log(f'Existing checkout preserved: {dest}');return
   dest.parent.mkdir(parents=True,exist_ok=True);run('git','clone','--depth','1',url,dest)
  stamp=datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f'); backup=HOME/'.local/state/linux-setup/backups'/stamp
  def save(p):
   if p.exists() or p.is_symlink():
    dest=backup/p.relative_to(HOME);dest.parent.mkdir(parents=True,exist_ok=True);shutil.move(str(p),str(dest));self.log(f'Backup: {dest}');return dest
  def dots():
   install(['stow'])
   for pkg in sorted((ROOT/'dotfiles').iterdir()):
    moved=[]
    try:
     for f in pkg.rglob('*'):
      if not f.is_file():continue
      target=HOME/f.relative_to(pkg)
      if target.is_symlink() and target.resolve()==f.resolve():continue
      if target.exists() or target.is_symlink():
       old=save(target);moved.append((target,old))
     run('stow','--no-folding','-n','-d',ROOT/'dotfiles','-t',HOME,pkg.name)
     run('stow','--no-folding','-d',ROOT/'dotfiles','-t',HOME,pkg.name)
    except Exception:
     for target,old in reversed(moved):
      if not target.exists() and not target.is_symlink():shutil.move(str(old),str(target))
     raise
  failures=[]
  for key in selected:
   try:
    if key in GROUPS:install(GROUPS[key])
    if key=='rime':
     with tempfile.TemporaryDirectory() as tmp:
      repo=Path(tmp)/'repo';run('git','clone','--depth','1','https://github.com/Wmomood/rime-data',repo)
      source=repo/'data'
      if not source.is_dir() or not list(source.glob('*.yaml')):raise RuntimeError('RIME data missing or unexpected structure')
      target=HOME/'.local/share/fcitx5/rime'; target.mkdir(parents=True,exist_ok=True)
      # Merge tracked source files; preserve learned dictionaries and other local data.
      for f in source.rglob('*'):
       if f.is_symlink():raise RuntimeError('Unexpected RIME symlink')
       if not f.is_file():continue
       t=target/f.relative_to(source);t.parent.mkdir(parents=True,exist_ok=True)
       if t.exists() or t.is_symlink():save(t)
       shutil.copy2(f,t)
      self.log('Select Rime in fcitx5-configtool and Deploy / 在輸入法設定加入 Rime 並重新部署')
    elif key=='shell':
     omz=HOME/'.oh-my-zsh';clone('https://github.com/ohmyzsh/ohmyzsh.git',omz)
     for name,org,folder in [('powerlevel10k','romkatv','themes'),('zsh-autosuggestions','zsh-users','plugins'),('zsh-syntax-highlighting','zsh-users','plugins'),('zsh-completions','zsh-users','plugins')]:clone(f'https://github.com/{org}/{name}.git',omz/'custom'/folder/name)
     self.log('Run p10k configure; install MesloLGS NF if needed / 視需要安裝 Nerd Font')
    elif key=='dots':dots()
    elif key=='zen':
     install(['flatpak']);run('flatpak','remote-add','--user','--if-not-exists','flathub','https://flathub.org/repo/flathub.flatpakrepo');run('flatpak','install','--user','-y','flathub','app.zen_browser.zen')
    elif key=='gpu':
     version=subprocess.check_output(['rpm','-E','%fedora'],text=True).strip()
     install(['mokutil']);run('mokutil','--sb-state')
     install([f'https://download1.rpmfusion.org/{kind}/fedora/rpmfusion-{kind}-release-{version}.noarch.rpm' for kind in ('free','nonfree')]);install(['akmod-nvidia','xorg-x11-drv-nvidia-cuda','mokutil']);run('sudo','akmods','--force');run('modinfo','-F','license','nvidia');self.log('Check RPM Fusion Secure Boot instructions before reboot; Blackwell requires open kernel modules. Verify driver branch. / 重開前確認開放核心模組與 Secure Boot 簽章。')
    elif key=='autostart':
     d=HOME/'.config/hypr'; files=[p for p in (d/'hyprland.lua',d/'hyprland.conf') if p.is_file()]
     if len(files)!=1:raise RuntimeError('Start Hyprland once; exactly one config required')
     p=files[0];s=p.read_text();marker='linux-setup-autostart'
     if marker not in s:
      if 'noctalia' in s or 'fcitx5' in s:raise RuntimeError('Existing autostart detected; edit manually')
      if p.is_symlink():raise RuntimeError('Linked Hyprland config: edit repository manually')
      old=save(p); extra='\n-- '+marker+'\nhl.on("hyprland.start", function()\n hl.exec_cmd("noctalia")\n hl.exec_cmd("fcitx5 -d")\nend)\n' if p.suffix=='.lua' else '\n# '+marker+'\nexec-once = noctalia\nexec-once = fcitx5 -d\n';p.write_text(s+extra)
    elif key=='chsh':run('chsh','-s',shutil.which('zsh') or '/usr/bin/zsh')
    elif key=='sddm':install(['sddm'])
    elif key=='greetd':install(['greetd','tuigreet'])
    self.log('OK / 完成: '+key)
   except Exception as e:failures.append(key);self.log('FAILED / 失敗: '+key+' '+str(e))
  self.log('Finished / 結束. Failed / 失敗: '+(', '.join(failures) or 'none')+'\nBackup / 備份: '+str(backup))
  self.call_from_thread(setattr,self.query_one('#apply',Button),'disabled',False)
if __name__=='__main__':
 if os.geteuid()==0:sys.exit('Run as normal user')
 Setup().run()

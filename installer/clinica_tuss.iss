; ─────────────────────────────────────────────────────────────────────────────
;  ClinicaTUSS — Script Inno Setup
;
;  Pré-requisitos:
;    1. Inno Setup instalado: https://jrsoftware.org/isdl.php
;    2. PyInstaller já rodado (--onedir) → pasta dist\ClinicaTUSS\ gerada
;
;  Uso:
;    Abra este arquivo no Inno Setup IDE e clique em Build, ou via linha de comando:
;    "C:\Program Files (x86)\Inno Setup 6\ISCC.exe" installer\clinica_tuss.iss
; ─────────────────────────────────────────────────────────────────────────────

#define AppName      "Clínica TUSS"
#ifndef AppVersion
  #define AppVersion "1.1.0"   ; sobrescrito por ISCC /DAppVersion=x.y.z no CI
#endif
#define AppPublisher "Bruno Catao"
#define AppExeName   "ClinicaTUSS.exe"
#define AppDir       "..\dist\ClinicaTUSS"

[Setup]
AppId={{A1B2C3D4-E5F6-7890-ABCD-EF1234567890}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
AppPublisherURL=https://github.com/brunogamacatao/saudemais
AppSupportURL=https://github.com/brunogamacatao/saudemais/issues
AppPublisher={#AppPublisher}

; Instalação por usuário — não exige privilégio de administrador
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog

DefaultDirName={autopf}\ClinicaTUSS
DefaultGroupName={#AppName}
AllowNoIcons=yes

; Pasta de saída do instalador gerado
OutputDir=..\dist\installer
OutputBaseFilename=ClinicaTUSS_Setup_{#AppVersion}

; Ícone do instalador
SetupIconFile=..\clinica_tuss\assets\icon.ico

; Compressão (lzma = máxima, um pouco mais lento para gerar)
Compression=lzma
SolidCompression=yes

; Wizard moderno
WizardStyle=modern
; WizardSmallImageFile=..\clinica_tuss\assets\wizard_small.bmp  ; BMP 55x58px — descomente se quiser imagem customizada

; Exige Windows 10 ou superior
MinVersion=10.0

; Permite instalar em x64 e x86
ArchitecturesInstallIn64BitMode=x64compatible

[Languages]
Name: "brazilianportuguese"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
; Copia toda a pasta gerada pelo PyInstaller --onedir
Source: "{#AppDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
; Atalho no Menu Iniciar
Name: "{group}\{#AppName}";       Filename: "{app}\{#AppExeName}"; IconFilename: "{app}\{#AppExeName}"
Name: "{group}\Desinstalar {#AppName}"; Filename: "{uninstallexe}"

; Atalho na Área de Trabalho (opcional — controlado pela Task acima)
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExeName}"; IconFilename: "{app}\{#AppExeName}"; Tasks: desktopicon

[Run]
; Oferece abrir o app ao final da instalação
Filename: "{app}\{#AppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(AppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
; Remove arquivos criados em runtime que não vieram do instalador
Type: filesandordirs; Name: "{app}"

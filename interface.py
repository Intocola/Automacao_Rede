import queue
import re
import threading
import time
from tkinter import messagebox
 
import customtkinter as ctk
 
from modulos.comum import GERADORES, ocultar_segredos
from servicos import executar_dispositivo
from validacao import ErroValidacao
 
ctk.set_appearance_mode("System")
ctk.set_default_color_theme("blue")
 
# ================= CONFIGURAÇÕES POR TIPO DE EQUIPAMENTO =================
CONFIGS_POR_TIPO = {
    "Switch": [
        "Hostname",
        "Configuração de VLAN",
        "IP de Interface (SVI)",
        "Portas Access/Trunk",
        "Spanning-Tree",
        "EtherChannel (Port-Channel)",
        "SNMP",
        "NTP",
        "Logging",
        "Usuários Locais",
        "Backup de Configuração"
    ],
    "Router": [
        "Hostname",
        "Configuração de IP de Interface",
        "Rota Estática",
        "Rota Default",
        "Roteamento Dinâmico",
        "NAT",
        "Access-List (ACL)",
        "SNMP",
        "NTP",
        "Logging",
        "Usuários Locais",
        "Backup de Configuração"
    ],
    "Servidor": [
        "Hostname",
        "Configuração de IP",
        "DNS",
        "Utilizadores do Sistema",
        "Firewall (UFW)",
        "Configuração SSH",
        "Backup de Configuração"
    ]
}
 
class App(ctk.CTk):
    def __init__(self):
        super().__init__()
 
        self.title("Automação de Configuração de Rede - ISDB")
        self.geometry("700x300")
        self.minsize(650, 280)
 
        self.dispositivos = []
        self.quantidade = 0
        self.indice_atual = 0
        self.dispositivo_temp = {}
 
        # ================= TÍTULO =================
        ctk.CTkLabel(
            self,
            text="Sistema de Automação de Configuração de Rede - ISDB",
            font=ctk.CTkFont(size=20, weight="bold")
        ).pack(pady=(25, 20))
 
        # ================= FRAME SUPERIOR =================
        self.frame_topo = ctk.CTkFrame(self)
        self.frame_topo.pack(padx=30, pady=10, fill="x")
 
        ctk.CTkLabel(
            self.frame_topo,
            text="Quantos dispositivos deseja configurar?",
            font=ctk.CTkFont(size=14, weight="bold")
        ).pack(side="left", padx=(20, 12), pady=20)
 
        self.entry_qtd = ctk.CTkEntry(self.frame_topo, width=90, placeholder_text="Ex: 3")
        self.entry_qtd.pack(side="left", padx=(0, 15), pady=20)
 
        self.btn_iniciar = ctk.CTkButton(
            self.frame_topo,
            text="Configurar Dispositivos",
            width=180,
            height=36,
            command=self.iniciar_processo
        )
        self.btn_iniciar.pack(side="left", padx=10, pady=20)
 
        # ================= INFORMAÇÃO =================
        self.label_info = ctk.CTkLabel(
            self,
            text="Nenhum dispositivo configurado ainda.",
            text_color="#aaaaaa",
            font=ctk.CTkFont(size=13)
        )
        self.label_info.pack(pady=20)
 
        # ================= BOTÕES =================
        self.frame_botoes = ctk.CTkFrame(self, fg_color="transparent")
        self.frame_botoes.pack(pady=15)
 
        self.btn_aplicar = ctk.CTkButton(
            self.frame_botoes, text="Aplicar Configurações", width=180, height=40,
            state="disabled", command=self.aplicar_configuracoes
        )
        self.btn_aplicar.pack(side="left", padx=10)
 
        self.btn_limpar = ctk.CTkButton(
            self.frame_botoes, text="Limpar Tudo", width=140, height=40,
            fg_color="#555555", hover_color="#333333", command=self.limpar_tudo
        )
        self.btn_limpar.pack(side="left", padx=10)
 
    # ==============================================================================
    def validar_ip(self, ip):
        padrao = r"^((25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\.){3}(25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)$"
        return re.match(padrao, ip) is not None
 
    def iniciar_processo(self):
        qtd = self.entry_qtd.get().strip()
        if not qtd.isdigit() or int(qtd) <= 0:
            messagebox.showwarning("Atenção", "Informe uma quantidade válida de dispositivos.")
            return
 
        self.quantidade = int(qtd)
        self.dispositivos = []
        self.indice_atual = 0
        self.dispositivo_temp = {}
        self.label_info.configure(text=f"Configurando dispositivo 1 de {self.quantidade}...")
        self.abrir_popup_tipo_e_ssh()
 
    # ==============================================================================
    # POPUP 1: TIPO DE EQUIPAMENTO + SSH
    # ==============================================================================
    def abrir_popup_tipo_e_ssh(self):
        if self.indice_atual >= self.quantidade:
            self.label_info.configure(
                text=f"Dados de {self.quantidade} dispositivo(s) recolhidos. Clique em 'Aplicar Configurações'.",
                text_color="#2ecc71"
            )
            self.btn_aplicar.configure(state="normal")
            messagebox.showinfo("Dados recolhidos", "Clique em 'Aplicar Configurações' para executar nos equipamentos.")
            return
 
        numero = self.indice_atual + 1
        popup = ctk.CTkToplevel(self)
        popup.title(f"Dispositivo {numero} de {self.quantidade}")
        popup.geometry("500x570")
        popup.resizable(False, False)
        popup.grab_set()
        popup.geometry(f"+{self.winfo_rootx()+100}+{self.winfo_rooty()+40}")
 
        ctk.CTkLabel(popup, text=f"Dispositivo {numero} de {self.quantidade}",
                     font=ctk.CTkFont(size=16, weight="bold")).pack(pady=(18, 6))
        ctk.CTkLabel(popup, text="Campos marcados com * são obrigatórios",
                     text_color="#e67e22", font=ctk.CTkFont(size=12)).pack(pady=(0, 10))
 
        frame = ctk.CTkFrame(popup, fg_color="transparent")
        frame.pack(padx=30, pady=5, fill="both", expand=True)
 
        ctk.CTkLabel(frame, text="Tipo de Equipamento: *", anchor="w").pack(fill="x", pady=(5, 3))
        combo_tipo = ctk.CTkComboBox(frame, values=["Switch", "Router", "Servidor"], width=320, state="readonly")
        combo_tipo.pack(anchor="w")
        combo_tipo.set("Switch")
 
        campos = {}
 
        def criar_campo(texto, chave, placeholder="", show=None):
            ctk.CTkLabel(frame, text=texto, anchor="w").pack(fill="x", pady=(10, 3))
            entry = ctk.CTkEntry(frame, width=320, placeholder_text=placeholder, show=show)
            entry.pack(anchor="w")
            campos[chave] = entry
 
        criar_campo("Endereço IP: *", "ip", "Ex: 192.168.1.10")
        criar_campo("Usuário SSH: *", "usuario", "admin")
        criar_campo("Senha SSH: *", "senha", show="*")
        criar_campo("Porta SSH: *", "porta", "22")
        campos["porta"].insert(0, "22")
 
        def alternar_senha():
            campos["senha"].configure(show="" if mostrar_senha.get() else "*")
 
        mostrar_senha = ctk.CTkCheckBox(frame, text="Mostrar senha", command=alternar_senha)
        mostrar_senha.pack(anchor="w", pady=(8, 0))
 
        def proximo():
            ip = campos["ip"].get().strip()
            usuario = campos["usuario"].get().strip()
            senha = campos["senha"].get().strip()
            porta = campos["porta"].get().strip()
 
            if not ip:
                messagebox.showwarning("Campo obrigatório", "O campo Endereço IP é obrigatório.", parent=popup)
                return
            if not self.validar_ip(ip):
                messagebox.showwarning("IP inválido", "O endereço IP informado não é válido.\nExemplo: 192.168.1.10", parent=popup)
                return
            if not usuario:
                messagebox.showwarning("Campo obrigatório", "O campo Usuário SSH é obrigatório.", parent=popup)
                return
            if not senha:
                messagebox.showwarning("Campo obrigatório", "O campo Senha SSH é obrigatório.", parent=popup)
                return
            if not porta or not porta.isdigit():
                messagebox.showwarning("Campo obrigatório", "A Porta SSH é obrigatória e deve ser um número.", parent=popup)
                return
 
            self.dispositivo_temp = {
                "numero": numero,
                "tipo_equipamento": combo_tipo.get(),
                "ip": ip,
                "usuario": usuario,
                "senha": senha,
                "porta": porta
            }
            popup.destroy()
            self.abrir_popup_tipo_config()
 
        frame_btn = ctk.CTkFrame(popup, fg_color="transparent")
        frame_btn.pack(pady=18)
        ctk.CTkButton(frame_btn, text="Próximo", width=140, command=proximo).pack(side="left", padx=8)
        ctk.CTkButton(frame_btn, text="Cancelar", width=110, fg_color="#555555",
                      hover_color="#333333", command=popup.destroy).pack(side="left", padx=8)
 
    # ==============================================================================
    # POPUP 2: TIPO DE CONFIGURAÇÃO
    # ==============================================================================
    def abrir_popup_tipo_config(self):
        tipo_eq = self.dispositivo_temp["tipo_equipamento"]
        lista_configs = CONFIGS_POR_TIPO.get(tipo_eq, [])
 
        popup = ctk.CTkToplevel(self)
        popup.title("Tipo de Configuração")
        popup.geometry("480x340")
        popup.resizable(False, False)
        popup.grab_set()
        popup.geometry(f"+{self.winfo_rootx()+120}+{self.winfo_rooty()+70}")
 
        ctk.CTkLabel(popup, text=f"Dispositivo {self.dispositivo_temp['numero']} – {self.dispositivo_temp['ip']}",
                     font=ctk.CTkFont(size=14, weight="bold")).pack(pady=(20, 6))
        ctk.CTkLabel(popup, text=f"Tipo de Equipamento: {tipo_eq}", text_color="#aaaaaa").pack(pady=(0, 15))
 
        ctk.CTkLabel(popup, text="Escolha o tipo de configuração: *").pack(pady=(5, 8))
 
        combo = ctk.CTkComboBox(popup, values=lista_configs, width=360, state="readonly")
        combo.pack(pady=5)
        if lista_configs:
            combo.set(lista_configs[0])
 
        def proximo():
            if not combo.get():
                messagebox.showwarning("Campo obrigatório", "Selecione um tipo de configuração.", parent=popup)
                return
            self.dispositivo_temp["tipo_config"] = combo.get()
            popup.destroy()
            self.abrir_popup_parametros()
 
        frame_btn = ctk.CTkFrame(popup, fg_color="transparent")
        frame_btn.pack(pady=30)
        ctk.CTkButton(frame_btn, text="Próximo", width=140, command=proximo).pack(side="left", padx=8)
        ctk.CTkButton(frame_btn, text="Voltar", width=110, fg_color="#555555",
                      hover_color="#333333",
                      command=lambda: [popup.destroy(), self.abrir_popup_tipo_e_ssh()]).pack(side="left", padx=8)
 
    # ==============================================================================
    # POPUP 3: PARÂMETROS
    # ==============================================================================
    def abrir_popup_parametros(self):
        tipo_eq = self.dispositivo_temp["tipo_equipamento"]
        tipo_cfg = self.dispositivo_temp["tipo_config"]
 
        popup = ctk.CTkToplevel(self)
        popup.title(f"Parâmetros - {tipo_cfg}")
        popup.geometry("560x600")
        popup.resizable(False, False)
        popup.grab_set()
        popup.geometry(f"+{self.winfo_rootx()+90}+{self.winfo_rooty()+15}")
 
        ctk.CTkLabel(popup, text=f"Parâmetros: {tipo_cfg}",
                     font=ctk.CTkFont(size=15, weight="bold")).pack(pady=(14, 3))
        ctk.CTkLabel(popup, text=f"{tipo_eq}  |  {self.dispositivo_temp['ip']}",
                     text_color="#aaaaaa").pack(pady=(0, 4))
        ctk.CTkLabel(popup, text="Todos os campos marcados com * são obrigatórios",
                     text_color="#e67e22", font=ctk.CTkFont(size=12)).pack(pady=(0, 8))
 
        frame_container = ctk.CTkScrollableFrame(popup, width=500, height=400)
        frame_container.pack(padx=20, pady=5, fill="both", expand=True)
 
        campos = {}
        campos_obrigatorios = []
 
        def add_campo(label, chave, placeholder="", obrigatorio=True):
            texto_label = f"{label} *" if obrigatorio else label
            ctk.CTkLabel(frame_container, text=texto_label, anchor="w").pack(fill="x", pady=(8, 3))
            entry = ctk.CTkEntry(frame_container, width=440, placeholder_text=placeholder,
                                 show="*" if chave == "password" else None)
            entry.pack(anchor="w", pady=(0, 3))
            campos[chave] = entry
            if obrigatorio:
                campos_obrigatorios.append(chave)
 
        # ---------- Campos dinâmicos (iguais à versão anterior) ----------
        if tipo_cfg == "Hostname":
            add_campo("Hostname", "hostname", "SW-ANDAR-1" if tipo_eq == "Switch" else "RT-BORDA-01")
 
        elif tipo_cfg == "Configuração de VLAN":
            add_campo("VLAN ID", "vlan_id", "10")
            add_campo("Nome da VLAN", "vlan_nome", "VOZ")
            add_campo("Portas (ex: Fa0/1 ou Fa0/1-15)", "portas", "Fa0/1-10")
 
        elif tipo_cfg in ["IP de Interface (SVI)", "Configuração de IP de Interface", "Configuração de IP"]:
            ctk.CTkLabel(frame_container, text="Selecione a Interface: *", anchor="w").pack(fill="x", pady=(8, 3))
            if tipo_eq == "Switch":
                interfaces = ["Vlan1", "Vlan10", "Vlan20", "Vlan30", "Vlan100"]
            elif tipo_eq == "Router":
                interfaces = ["GigabitEthernet0/0", "GigabitEthernet0/1", "GigabitEthernet0/2",
                              "FastEthernet0/0", "FastEthernet0/1", "Serial0/0/0", "Serial0/0/1"]
            else:
                interfaces = ["eth0", "eth1", "ens33", "ens34", "enp0s3"]
 
            combo_interface = ctk.CTkComboBox(frame_container, values=interfaces, width=440, state="readonly")
            combo_interface.pack(anchor="w", pady=(0, 8))
            combo_interface.set(interfaces[0])
            campos["interface"] = combo_interface
            campos_obrigatorios.append("interface")
 
            add_campo("Endereço IP", "ip_addr", "192.168.10.1")
            add_campo("Máscara", "mascara", "255.255.255.0")
            if tipo_eq == "Servidor":
                add_campo("Gateway", "gateway", "192.168.10.254")
 
        elif tipo_cfg == "Portas Access/Trunk":
            add_campo("Portas (ex: Fa0/1 ou Fa0/1-15)", "portas", "Fa0/1-8")
 
            ctk.CTkLabel(frame_container, text="Modo da Porta: *", anchor="w").pack(fill="x", pady=(12, 4))
            modo_var = ctk.StringVar(value="access")
            frame_modo = ctk.CTkFrame(frame_container, fg_color="transparent")
            frame_modo.pack(anchor="w", pady=(0, 8))
 
            def alternar_vlan():
                if modo_var.get() == "access":
                    entry_vlan.configure(state="normal")
                    label_vlan.configure(text="VLAN (obrigatório para Access): *")
                else:
                    entry_vlan.delete(0, "end")
                    entry_vlan.configure(state="disabled")
                    label_vlan.configure(text="VLAN (não necessário para Trunk)")
 
            ctk.CTkRadioButton(frame_modo, text="Access", variable=modo_var, value="access",
                               command=alternar_vlan).pack(side="left", padx=(0, 20))
            ctk.CTkRadioButton(frame_modo, text="Trunk", variable=modo_var, value="trunk",
                               command=alternar_vlan).pack(side="left")
 
            label_vlan = ctk.CTkLabel(frame_container, text="VLAN (obrigatório para Access): *", anchor="w")
            label_vlan.pack(fill="x", pady=(8, 3))
            entry_vlan = ctk.CTkEntry(frame_container, width=440, placeholder_text="Ex: 10")
            entry_vlan.pack(anchor="w")
            campos["vlan"] = entry_vlan
            campos["modo"] = modo_var
            campos_obrigatorios.append("portas")
 
        elif tipo_cfg == "Spanning-Tree":
            add_campo("Modo (pvst / rapid-pvst / mst)", "modo_stp", "rapid-pvst")
            add_campo("Prioridade (ex: 4096)", "prioridade", "4096")
 
        elif tipo_cfg == "EtherChannel (Port-Channel)":
            add_campo("Número do Port-Channel", "po_numero", "1")
            add_campo("Portas membros (ex: Gi0/1,Gi0/2)", "portas", "Gi0/1,Gi0/2")
            add_campo("Modo (active / passive / on)", "modo", "active")
 
        elif tipo_cfg == "Rota Estática":
            add_campo("Rede de Destino", "rede", "10.10.10.0")
            add_campo("Máscara de Sub-rede (normal)", "mascara", "255.255.255.0")
            add_campo("Next-Hop", "next_hop", "192.168.1.1")
 
        elif tipo_cfg == "Rota Default":
            add_campo("Next-Hop da rota default", "next_hop", "192.168.1.1")
 
        elif tipo_cfg == "Roteamento Dinâmico":
            ctk.CTkLabel(frame_container, text="Protocolo de Roteamento: *", anchor="w").pack(fill="x", pady=(8, 3))
            protocolo_var = ctk.StringVar(value="OSPF")
 
            frame_proto = ctk.CTkFrame(frame_container, fg_color="transparent")
            frame_proto.pack(anchor="w", pady=(0, 10))
 
            frame_campos_proto = ctk.CTkFrame(frame_container, fg_color="transparent")
            frame_campos_proto.pack(fill="x", pady=5)
 
            # Lista que vai guardar as redes adicionadas
            redes_adicionadas = []
 
            def limpar_frame_proto():
                for widget in frame_campos_proto.winfo_children():
                    widget.destroy()
 
            def atualizar_campos_protocolo():
                limpar_frame_proto()
                redes_adicionadas.clear()
 
                proto = protocolo_var.get()
                campos["protocolo"] = protocolo_var
 
                # Campos específicos do protocolo
                if proto == "OSPF":
                    ctk.CTkLabel(frame_campos_proto, text="Process ID: *", anchor="w").pack(fill="x", pady=(6, 3))
                    entry_process = ctk.CTkEntry(frame_campos_proto, width=440, placeholder_text="1")
                    entry_process.pack(anchor="w")
                    entry_process.insert(0, "1")
                    campos["process_id"] = entry_process
 
                    ctk.CTkLabel(frame_campos_proto, text="Área: *", anchor="w").pack(fill="x", pady=(8, 3))
                    entry_area = ctk.CTkEntry(frame_campos_proto, width=440, placeholder_text="0")
                    entry_area.pack(anchor="w")
                    entry_area.insert(0, "0")
                    campos["area"] = entry_area
 
                elif proto == "EIGRP":
                    ctk.CTkLabel(frame_campos_proto, text="AS Number: *", anchor="w").pack(fill="x", pady=(6, 3))
                    entry_as = ctk.CTkEntry(frame_campos_proto, width=440, placeholder_text="100")
                    entry_as.pack(anchor="w")
                    entry_as.insert(0, "100")
                    campos["as_number"] = entry_as
 
                elif proto == "RIP":
                    ctk.CTkLabel(frame_campos_proto, text="Versão (1 ou 2): *", anchor="w").pack(fill="x", pady=(6, 3))
                    entry_versao = ctk.CTkEntry(frame_campos_proto, width=440, placeholder_text="2")
                    entry_versao.pack(anchor="w")
                    entry_versao.insert(0, "2")
                    campos["versao"] = entry_versao
 
                # ========== SECÇÃO DE REDES (comum a todos) ==========
                ctk.CTkLabel(frame_campos_proto, text="Redes a anunciar:",
                             font=ctk.CTkFont(weight="bold"), anchor="w").pack(fill="x", pady=(15, 6))
 
                # Frame para adicionar rede
                frame_add = ctk.CTkFrame(frame_campos_proto, fg_color="transparent")
                frame_add.pack(fill="x", pady=4)
 
                ctk.CTkLabel(frame_add, text="Rede:", width=60).pack(side="left")
                entry_rede = ctk.CTkEntry(frame_add, width=140, placeholder_text="192.168.10.0")
                entry_rede.pack(side="left", padx=(5, 10))
 
                ctk.CTkLabel(frame_add, text="Wildcard:", width=70).pack(side="left")
                entry_wildcard = ctk.CTkEntry(frame_add, width=120, placeholder_text="0.0.0.255")
                entry_wildcard.pack(side="left", padx=(5, 10))
 
                # Lista visual das redes
                frame_lista = ctk.CTkFrame(frame_campos_proto)
                frame_lista.pack(fill="x", pady=(8, 5))
 
                label_lista = ctk.CTkLabel(frame_lista, text="Nenhuma rede adicionada ainda.",
                                           text_color="#888888", anchor="w")
                label_lista.pack(fill="x", padx=10, pady=8)
 
                def atualizar_lista_visual():
                    for widget in frame_lista.winfo_children():
                        widget.destroy()
 
                    if not redes_adicionadas:
                        ctk.CTkLabel(frame_lista, text="Nenhuma rede adicionada ainda.",
                                     text_color="#888888", anchor="w").pack(fill="x", padx=10, pady=8)
                        return
 
                    for i, rede in enumerate(redes_adicionadas):
                        linha = ctk.CTkFrame(frame_lista, fg_color="transparent")
                        linha.pack(fill="x", pady=2, padx=5)
 
                        ctk.CTkLabel(linha, text=f"{rede['rede']}  {rede['wildcard']}",
                                     anchor="w").pack(side="left", fill="x", expand=True)
 
                        def remover(idx=i):
                            redes_adicionadas.pop(idx)
                            atualizar_lista_visual()
 
                        ctk.CTkButton(linha, text="X", width=30, height=24,
                                      fg_color="#c0392b", hover_color="#922b21",
                                      command=remover).pack(side="right")
 
                def adicionar_rede():
                    rede = entry_rede.get().strip()
                    wildcard = entry_wildcard.get().strip()
 
                    if not rede:
                        messagebox.showwarning("Campo vazio", "Informe a rede.", parent=popup)
                        return
                    if not self.validar_ip(rede):
                        messagebox.showwarning("Rede inválida", "O endereço de rede não é válido.", parent=popup)
                        return
                    if not wildcard:
                        messagebox.showwarning("Campo vazio", "Informe a máscara wildcard (invertida).", parent=popup)
                        return
                    if not self.validar_ip(wildcard):
                        messagebox.showwarning("Wildcard inválida", "A máscara wildcard não é válida.\nExemplo: 0.0.0.255", parent=popup)
                        return
 
                    redes_adicionadas.append({"rede": rede, "wildcard": wildcard})
                    entry_rede.delete(0, "end")
                    entry_wildcard.delete(0, "end")
                    atualizar_lista_visual()
 
                ctk.CTkButton(frame_add, text="+ Adicionar Rede", width=120, height=28,
                              command=adicionar_rede).pack(side="left", padx=(8, 0))
 
                # Guardamos a lista no dicionário de campos para usar no confirmar
                campos["redes_lista"] = redes_adicionadas
 
            for proto in ["OSPF", "EIGRP", "RIP"]:
                ctk.CTkRadioButton(frame_proto, text=proto, variable=protocolo_var, value=proto,
                                   command=atualizar_campos_protocolo).pack(side="left", padx=(0, 18))
 
            atualizar_campos_protocolo()
 
        elif tipo_cfg == "NAT":
            add_campo("Interface Interna (inside)", "interface_inside", "GigabitEthernet0/0")
            add_campo("Interface Externa (outside)", "interface_outside", "GigabitEthernet0/1")
            add_campo("Tipo (overload / pool)", "tipo_nat", "overload")
 
        elif tipo_cfg == "Access-List (ACL)":
            add_campo("Número ou Nome da ACL", "acl_id", "100")
            add_campo("Tipo (standard / extended)", "tipo_acl", "extended")
            add_campo("Regra (ex: permit ip any any)", "regra", "permit ip any any")
 
        elif tipo_cfg == "SNMP":
            add_campo("Community", "community", "public")
            add_campo("Localização", "localizacao", "Maputo - ISDB")
            add_campo("Contato", "contato", "admin@isdb.ac.mz")
 
        elif tipo_cfg == "NTP":
            add_campo("Servidor NTP", "servidor_ntp", "pool.ntp.org")
 
        elif tipo_cfg == "Logging":
            add_campo("Servidor de Log (IP)", "servidor_log", "192.168.1.100")
            add_campo("Nível (ex: informational)", "nivel", "informational")
 
        elif tipo_cfg in ["Usuários Locais", "Utilizadores do Sistema"]:
            add_campo("Nome do usuário", "username", "admin")
            add_campo("Senha", "password", "")
            add_campo("Privilégio (0-15)", "privilege", "15")
 
        elif tipo_cfg == "DNS":
            add_campo("Servidor DNS primário", "dns1", "8.8.8.8")
            add_campo("Servidor DNS secundário", "dns2", "8.8.4.4")
 
        elif tipo_cfg == "Firewall (UFW)":
            add_campo("Ação (allow / deny)", "acao", "allow")
            add_campo("Porta ou serviço (ex: 22 ou ssh)", "porta", "22")
 
        elif tipo_cfg == "Configuração SSH":
            add_campo("Porta SSH", "porta_ssh", "22")
            add_campo("Permitir root login (yes/no)", "root_login", "no")
 
        elif tipo_cfg == "Backup de Configuração":
            add_campo("Nome do arquivo (opcional)", "nome_arquivo", "backup_dispositivo.txt", obrigatorio=False)
 
        # ---------- Confirmar parâmetros ----------
        def confirmar_parametros():
            parametros = {}
            faltando = []
 
            for chave, widget in campos.items():
                if chave == "redes_lista":
                    continue  # tratado à parte
 
                if isinstance(widget, ctk.StringVar):
                    valor = widget.get()
                elif isinstance(widget, ctk.CTkComboBox):
                    valor = widget.get()
                else:
                    valor = widget.get().strip()
                parametros[chave] = valor
 
                if chave in campos_obrigatorios and not valor:
                    faltando.append(chave)
 
            # Tratamento especial para redes do roteamento dinâmico
            if tipo_cfg == "Roteamento Dinâmico":
                redes = campos.get("redes_lista", [])
                if not redes:
                    messagebox.showwarning("Redes em falta",
                                           "Adicione pelo menos uma rede para anunciar.",
                                           parent=popup)
                    return
                parametros["redes"] = redes  # lista de dicionários
 
            # Caso Access/Trunk
            if tipo_cfg == "Portas Access/Trunk":
                if parametros.get("modo") == "access" and not parametros.get("vlan"):
                    faltando.append("vlan")
 
            if faltando:
                messagebox.showwarning(
                    "Campos obrigatórios em falta",
                    "Os seguintes campos são obrigatórios e estão vazios:\n\n→ " +
                    "\n→ ".join(faltando),
                    parent=popup
                )
                return
 
            if "ip_addr" in parametros and parametros["ip_addr"] and not self.validar_ip(parametros["ip_addr"]):
                messagebox.showwarning("IP inválido", "O Endereço IP da interface não é válido.", parent=popup)
                return
 
            # Valida já com as regras dos módulos, antes do resumo
            if tipo_eq in ("Switch", "Router") and tipo_cfg in GERADORES:
                try:
                    GERADORES[tipo_cfg](parametros)
                except ErroValidacao as erro:
                    messagebox.showwarning("Dados inválidos", str(erro), parent=popup)
                    return
 
            self.dispositivo_temp["parametros"] = parametros
            popup.destroy()
            self.mostrar_resumo_dispositivo()
 
        frame_btn = ctk.CTkFrame(popup, fg_color="transparent")
        frame_btn.pack(pady=12)
        ctk.CTkButton(frame_btn, text="Confirmar Parâmetros", width=160, command=confirmar_parametros).pack(side="left", padx=8)
        ctk.CTkButton(frame_btn, text="Voltar", width=110, fg_color="#555555",
                      hover_color="#333333",
                      command=lambda: [popup.destroy(), self.abrir_popup_tipo_config()]).pack(side="left", padx=8)
 
    # ==============================================================================
    # POPUP DE RESUMO DE CADA DISPOSITIVO
    # ==============================================================================
    def pre_visualizar(self, disp):
        """Texto mostrado no resumo: o que será executado no equipamento."""
        tipo = disp["tipo_equipamento"]
        cfg = disp["tipo_config"]
        if tipo not in ("Switch", "Router"):
            return "Ainda não suportado: este equipamento será ignorado."
        if cfg == "Backup de Configuração":
            return "show running-config  ->  guardado na pasta 'backups'"
        if cfg not in GERADORES:
            return "Ainda não suportado: esta configuração será ignorada."
        try:
            return "\n".join(ocultar_segredos(GERADORES[cfg](disp["parametros"])))
        except ErroValidacao as erro:
            return f"Dados inválidos: {erro}"
 
    def mostrar_resumo_dispositivo(self):
        disp = self.dispositivo_temp
 
        popup = ctk.CTkToplevel(self)
        popup.title(f"Resumo - Dispositivo {disp['numero']}")
        popup.geometry("560x660")
        popup.resizable(False, False)
        popup.grab_set()
        popup.geometry(f"+{self.winfo_rootx()+110}+{self.winfo_rooty()+50}")
 
        ctk.CTkLabel(popup, text=f"Resumo do Dispositivo {disp['numero']}",
                     font=ctk.CTkFont(size=16, weight="bold")).pack(pady=(18, 10))
 
        # Frame com as informações
        frame_info = ctk.CTkFrame(popup)
        frame_info.pack(padx=25, pady=10, fill="both", expand=True)
 
        def linha(titulo, valor):
            f = ctk.CTkFrame(frame_info, fg_color="transparent")
            f.pack(fill="x", pady=4, padx=15)
            ctk.CTkLabel(f, text=f"{titulo}:", width=140, anchor="w",
                         font=ctk.CTkFont(weight="bold")).pack(side="left")
            ctk.CTkLabel(f, text=str(valor), anchor="w").pack(side="left", fill="x", expand=True)
 
        linha("Tipo de Equipamento", disp["tipo_equipamento"])
        linha("Endereço IP", disp["ip"])
        linha("Usuário SSH", disp["usuario"])
        linha("Porta SSH", disp["porta"])
        linha("Tipo de Configuração", disp["tipo_config"])
 
        ctk.CTkLabel(frame_info, text="Parâmetros:", font=ctk.CTkFont(weight="bold"),
                     anchor="w").pack(fill="x", padx=15, pady=(12, 4))
 
        params = disp.get("parametros", {})
        for chave, valor in params.items():
            if valor:
                linha(f"  • {chave}", "********" if chave == "password" else valor)
 
        ctk.CTkLabel(frame_info, text="Pré-visualização do que será executado:",
                     font=ctk.CTkFont(weight="bold"), anchor="w").pack(fill="x", padx=15, pady=(12, 4))
        caixa = ctk.CTkTextbox(frame_info, height=110)
        caixa.pack(fill="both", expand=True, padx=15, pady=(0, 10))
        caixa.insert("1.0", self.pre_visualizar(disp))
        caixa.configure(state="disabled")
 
        # Botões
        def confirmar_e_continuar():
            self.dispositivos.append(disp.copy())
            self.indice_atual += 1
            popup.destroy()
            self.label_info.configure(
                text=f"Dispositivo {disp['numero']} confirmado. "
                     f"{'Avançando...' if self.indice_atual < self.quantidade else 'Finalizando...'}"
            )
            self.abrir_popup_tipo_e_ssh()   # vai para o próximo ou finaliza
 
        def voltar_editar():
            popup.destroy()
            self.abrir_popup_parametros()   # volta para editar os parâmetros
 
        frame_btn = ctk.CTkFrame(popup, fg_color="transparent")
        frame_btn.pack(pady=15)
 
        ctk.CTkButton(frame_btn, text="Confirmar e Continuar", width=170,
                      command=confirmar_e_continuar).pack(side="left", padx=8)
        ctk.CTkButton(frame_btn, text="Voltar e Editar", width=130, fg_color="#555555",
                      hover_color="#333333", command=voltar_editar).pack(side="left", padx=8)
 
    # ==============================================================================
    def aplicar_configuracoes(self):
        if not self.dispositivos:
            messagebox.showwarning("Atenção", "Não existem dispositivos configurados.")
            return
        if not messagebox.askyesno("Confirmar", "Executar nos equipamentos?"):
            return
 
        botoes = (self.btn_aplicar, self.btn_limpar, self.btn_iniciar)
        for botao in botoes:
            botao.configure(state="disabled")
 
        # ---------- Popup de progresso ----------
        popup = ctk.CTkToplevel(self)
        popup.title("Execução das configurações")
        popup.geometry("620x470")
        popup.resizable(False, False)
        popup.grab_set()
        popup.geometry(f"+{self.winfo_rootx()+40}+{self.winfo_rooty()+30}")
        popup.protocol("WM_DELETE_WINDOW", lambda: None)  # não fechar a meio
 
        label_estado = ctk.CTkLabel(popup, text="A preparar...",
                                    font=ctk.CTkFont(size=15, weight="bold"))
        label_estado.pack(pady=(20, 8))
 
        barra = ctk.CTkProgressBar(popup, mode="indeterminate", width=540)
        barra.pack(pady=6)
        barra.start()
 
        label_tempo = ctk.CTkLabel(popup, text="Tempo decorrido: 00:00", text_color="#aaaaaa")
        label_tempo.pack(pady=(2, 10))
 
        ctk.CTkLabel(popup, text="Log de Execução:", anchor="w").pack(padx=25, fill="x")
        caixa_log = ctk.CTkTextbox(popup, height=250)
        caixa_log.pack(padx=25, pady=(4, 5), fill="both", expand=True)
        caixa_log.configure(state="disabled")
 
        def escrever(texto):
            caixa_log.configure(state="normal")
            caixa_log.insert("end", texto)
            caixa_log.see("end")
            caixa_log.configure(state="disabled")
 
        def fechar():
            popup.destroy()
            for botao in botoes:
                botao.configure(state="normal")
 
        btn_fechar = ctk.CTkButton(popup, text="Fechar", width=140, state="disabled", command=fechar)
        btn_fechar.pack(pady=14)
 
        # ---------- Trabalho em segundo plano ----------
        mensagens = queue.Queue()
        lista = list(self.dispositivos)
        inicio = time.monotonic()
        contagem = {"sucesso": 0, "erro": 0}
 
        def trabalhar():  # corre à parte, para a janela não bloquear
            total = len(lista)
            try:
                for i, d in enumerate(lista, 1):
                    mensagens.put(("estado", f"Dispositivo {i} de {total}: {d['ip']} | {d['tipo_config']}"))
                    mensagens.put(("log", f"→ {d['tipo_equipamento']} - {d['ip']} | {d['tipo_config']}\n"))
                    try:
                        resultado = executar_dispositivo(d)
                    except Exception as erro:
                        resultado = f"ERRO inesperado: {type(erro).__name__}"
                    mensagens.put(("log", f"   {resultado}\n\n"))
                    mensagens.put(("resultado", resultado.startswith(("SUCESSO", "IGNORADO"))))
            finally:
                mensagens.put(("fim", None))
 
        def actualizar():  # só esta função mexe na janela
            decorrido = int(time.monotonic() - inicio)
            label_tempo.configure(text=f"Tempo decorrido: {decorrido // 60:02d}:{decorrido % 60:02d}")
            while not mensagens.empty():
                tipo, valor = mensagens.get()
                if tipo == "estado":
                    label_estado.configure(text=valor)
                elif tipo == "log":
                    escrever(valor)
                elif tipo == "resultado":
                    contagem["sucesso" if valor else "erro"] += 1
                elif tipo == "fim":
                    barra.stop()
                    barra.configure(mode="determinate")
                    barra.set(1)
                    if contagem["erro"]:
                        cor = "#e74c3c"
                        resumo = f"Concluído com {contagem['erro']} erro(s)"
                    else:
                        cor = "#2ecc71"
                        resumo = "Concluído sem erros"
                    label_estado.configure(text=resumo, text_color=cor)
                    escrever(f"=== {resumo} ===\n")
                    self.label_info.configure(text=resumo, text_color=cor)
                    btn_fechar.configure(state="normal")
                    popup.protocol("WM_DELETE_WINDOW", fechar)
                    return
            self.after(200, actualizar)
 
        threading.Thread(target=trabalhar, daemon=True).start()
        actualizar()
 
    def limpar_tudo(self):
        self.entry_qtd.delete(0, "end")
        self.dispositivos = []
        self.indice_atual = 0
        self.label_info.configure(text="Nenhum dispositivo configurado ainda.", text_color="#aaaaaa")
        self.btn_aplicar.configure(state="disabled")
 
if __name__ == "__main__":
    app = App()
    app.mainloop()
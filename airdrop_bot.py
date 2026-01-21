import discord
from discord import app_commands
from discord.ext import commands
import asyncio
import random
import time
import unicodedata
import sys

# --- CONFIGURAÇÕES ---
TOKEN = "MTQ2MzI5OTEzMTQ3OTk0OTM2Mg.GPNHbm.pxgWOnfDDmvqIKtguq-DN0ttdehuttXfCU_9KU"
# Link da imagem que você enviou (hospedada no Imgur para garantir carregamento)
IMAGEM_AIRDROP = "https://media.discordapp.net/attachments/1364197720557879390/1463365011974918321/Gemini_Generated_Image_ehc00dehc00dehc0.png?ex=6971905e&is=69703ede&hm=2d5889d38cea55e15ff131adf270f5cf15c39e3d8d9c5de5d3392f8ca6384e05&=&format=webp&quality=lossless&width=1240&height=834" 

# Importação segura do banco de perguntas
try:
    from perguntas_db import PERGUNTAS_LISTA
except ImportError:
    print("ERRO: O arquivo perguntas_db.py não foi encontrado!")
    PERGUNTAS_LISTA = {"Quanto é 1 + 1?": "2"}

def normalizar_texto(texto):
    """Remove acentos, espaços extras e deixa em minúsculo para comparação justa."""
    if not texto: return ""
    texto = str(texto).strip().lower()
    texto = "".join(c for c in unicodedata.normalize('NFD', texto) if unicodedata.category(c) != 'Mn')
    return texto

class MyBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True
        intents.members = True
        super().__init__(command_prefix="!", intents=intents)

    async def setup_hook(self):
        await self.tree.sync()
        print(f"✅ Comandos sincronizados para {self.user}")

bot = MyBot()

class RespostaModal(discord.ui.Modal):
    def __init__(self, pergunta, resposta_correta, valor, view_original):
        super().__init__(title="🎁 RESGATE SEU AIRDROP")
        self.pergunta = pergunta
        self.resposta_correta = resposta_correta
        self.valor = valor
        self.view_original = view_original
        self.start_time = time.time()

        self.input_resposta = discord.ui.TextInput(
            label=f"Pergunta: {pergunta}"[:45],
            placeholder="Digite sua resposta aqui...",
            style=discord.TextStyle.short,
            required=True,
            max_length=100
        )
        self.add_item(self.input_resposta)

    async def on_submit(self, interaction: discord.Interaction):
        # 1. Verifica se já houve um vencedor
        if self.view_original.vencedor:
            await interaction.response.send_message("❌ Tarde demais! Alguém já resgatou este airdrop.", ephemeral=True)
            return

        # 2. Verifica o tempo de 20 segundos
        if time.time() - self.start_time > 20:
            await interaction.response.send_message("⏰ Tempo esgotado! Você demorou mais de 20 segundos.", ephemeral=True)
            return

        # 3. Validação da resposta
        if normalizar_texto(self.input_resposta.value) == normalizar_texto(self.resposta_correta):
            self.view_original.vencedor = interaction.user
            await self.view_original.finalizar_airdrop(interaction, self.valor)
        else:
            await interaction.response.send_message(f"❌ Resposta incorreta! Você digitou '{self.input_resposta.value}'.", ephemeral=True)

class AirdropView(discord.ui.View):
    def __init__(self, pergunta, resposta, valor):
        super().__init__(timeout=None)
        self.pergunta = pergunta
        self.resposta = resposta
        self.valor = valor
        self.vencedor = None

    @discord.ui.button(label="RESGATAR AGORA", style=discord.ButtonStyle.success, emoji="🎁")
    async def resgatar(self, interaction: discord.Interaction, button: discord.ui.Button):
        if self.vencedor:
            await interaction.response.send_message("❌ Este airdrop já foi encerrado!", ephemeral=True)
            return
        
        await interaction.response.send_modal(RespostaModal(self.pergunta, self.resposta, self.valor, self))

    async def finalizar_airdrop(self, interaction, valor):
        # Desativa o botão para evitar novos cliques
        for item in self.children:
            item.disabled = True
        
        # Cria o embed de vitória
        embed_vitoria = discord.Embed(
            title="🎉 AIRDROP RESGATADO!",
            description=f"O usuário {interaction.user.mention} foi o mais rápido e levou a recompensa!\n\n"
                        f"💰 **Prêmio:** `{valor} Créditos`\n"
                        f"🎫 **Instrução:** Abra um ticket para resgatar seu prêmio!",
            color=discord.Color.green()
        )
        embed_vitoria.set_image(url=IMAGEM_AIRDROP)
        embed_vitoria.set_footer(text="Boltz AirDrop - Parabéns ao vencedor!")
        
        try:
            # Tenta editar a mensagem original. Se falhar por permissão, envia uma nova.
            await interaction.message.edit(embed=embed_vitoria, view=self)
            await interaction.response.send_message(f"✅ Parabéns {interaction.user.mention}! Você ganhou `{valor}` créditos. Abra um ticket!", ephemeral=False)
        except discord.errors.Forbidden:
            # Se der erro 403, apenas envia a mensagem de vitória no canal
            await interaction.response.send_message(embed=embed_vitoria, content=f"✅ {interaction.user.mention} VENCEU!")

@bot.tree.command(name="airdrop", description="Lança um novo airdrop de créditos")
@app_commands.describe(creditos="Quantidade de créditos para o vencedor")
async def airdrop(interaction: discord.Interaction, creditos: int):
    pergunta, resposta = random.choice(list(PERGUNTAS_LISTA.items()))
    
    embed = discord.Embed(
        title="🎁 NOVO AIRDROP DISPONÍVEL!",
        description=f"Um novo airdrop de **{creditos} Créditos** foi lançado!\n\n"
                    f"**Como participar:**\n"
                    f"1. Clique no botão abaixo.\n"
                    f"2. Responda à pergunta em menos de **20 segundos**.\n"
                    f"3. O primeiro a acertar ganha!\n\n"
                    f"✨ **Boa sorte a todos!**",
        color=discord.Color.blue()
    )
    embed.set_image(url=IMAGEM_AIRDROP)
    embed.set_footer(text="Boltz AirDrop - O mais rápido vence!")
    
    view = AirdropView(pergunta, resposta, creditos)
    await interaction.response.send_message(content="@everyone", embed=embed, view=view)

@bot.event
async def on_ready():
    print(f'🚀 Bot online como {bot.user.name}')

if __name__ == "__main__":
    bot.run(TOKEN)
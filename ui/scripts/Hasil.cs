using Godot;

public partial class Hasil : CanvasLayer
{
	private System.Action _aksiUtama;
	private Input.MouseModeEnum _mouse;

	public override void _Ready()
	{
		ProcessMode = ProcessModeEnum.Always;
		Layer = 20;
		AddToGroup("hasil");
		GetNode<Control>("Control").Visible = false;

		GetNode<Button>("%UtamaButton").Pressed += () =>
		{
			Tutup();
			_aksiUtama?.Invoke();
		};
		GetNode<Button>("%MenuButton").Pressed += () =>
		{
			Tutup();
			Input.MouseMode = Input.MouseModeEnum.Visible;
			GetNode<Transisi>("/root/Transisi").PindahKe("res://ui/scene/MainMenu.tscn");
		};
	}

	public void TampilMenang(int bintang, int sisaDetik, int salah) =>
		Tampil("RUANGAN AMAN!", bintang,
			sisaDetik < 0 ? $"Salah {salah}" : $"Sisa waktu {sisaDetik} · Salah {salah}",
			"LANJUT", () => GetTree().CallGroup("ronde", "LanjutLevel"));

	public void TampilKalah(int terpasang, int total, int salah) =>
		Tampil("PATROLI TIBA!", 0, $"Terpasang {terpasang}/{total} · Salah {salah}",
			"COBA LAGI", () => GetTree().ReloadCurrentScene());

	public void TampilAkhir(int detik, int salah, int bintang) =>
		Tampil("MUSEUM AMAN", bintang, $"Waktu {detik} detik · Salah {salah}",
			"MAIN LAGI", () => GetNode<Transisi>("/root/Transisi").PindahKe("res://world/Level1.tscn"));

	private void Tampil(string judul, int bintang, string info, string tombol, System.Action aksi)
	{
		GetNode<Label>("%Judul").Text = judul;
		var label = GetNode<Label>("%Bintang");
		label.Text = new string('★', bintang);
		label.Visible = bintang > 0;
		GetNode<Label>("%Info").Text = info;
		GetNode<Button>("%UtamaButton").Text = tombol;
		_aksiUtama = aksi;

		_mouse = Input.MouseMode;
		Input.MouseMode = Input.MouseModeEnum.Visible;
		GetNode<Control>("Control").Visible = true;
		GetTree().Paused = true;
	}

	private void Tutup()
	{
		GetTree().Paused = false;
		Input.MouseMode = _mouse;
		GetNode<Control>("Control").Visible = false;
	}
}

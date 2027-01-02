using Godot;

public partial class Hasil : CanvasLayer
{
	private System.Action _aksiUtama;
	private Input.MouseModeEnum _mouse;
	private Control _akar;

	public override void _Ready()
	{
		ProcessMode = ProcessModeEnum.Always;
		Layer = 20;
		AddToGroup("hasil");
		_akar = GetNodeOrNull<Control>("Akar") ?? GetNode<Control>("Control");
		_akar.Visible = false;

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
			sisaDetik < 0 ? $"Total kesalahan: {salah}" : $"Sisa waktu {sisaDetik} · Total kesalahan: {salah}",
			"LANJUT", () => GetTree().CallGroup("ronde", "LanjutLevel"));

	public void TampilKalah(int terpasang, int total, int salah) =>
		Tampil("PATROLI TIBA!", 0, $"Terpasang {terpasang}/{total} · Total kesalahan: {salah}",
			"COBA LAGI", () => GetTree().CallGroup("ronde", "UlangiLevel"));

	public void TampilAkhir(int detik, int salah, int bintang) =>
		Tampil("MUSEUM AMAN", bintang, $"Waktu {detik} detik · Total kesalahan: {salah}",
			"MAIN LAGI", () =>
			{
				Interaksi.TotalSalah = 0;
				Interaksi.TotalDetik = 0;
				GetNode<Transisi>("/root/Transisi").PindahKe("res://gameplay/Game.tscn");
			});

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
		_akar.Visible = true;
		GetTree().Paused = true;
		GetTree().CallGroup("suara", judul == "PATROLI TIBA!" ? "Kalah" : "Menang");
	}

	private void Tutup()
	{
		GetTree().Paused = false;
		Input.MouseMode = _mouse;
		_akar.Visible = false;
	}
}

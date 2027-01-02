using Godot;

public partial class Suara : Node
{
	[Export] public AudioStream SuaraAmbil;
	[Export] public AudioStream SuaraBenar;
	[Export] public AudioStream SuaraSalah;
	[Export] public AudioStream SuaraLangkah;
	[Export] public AudioStream SuaraDetak;
	[Export] public AudioStream JingleMenang;
	[Export] public AudioStream JingleKalah;

	[Export] public float VolumeLangkah = -20;
	[Export] public float JedaJalan = 0.65f;
	[Export] public float JedaLari = 0.45f;
	[Export] public float DetakMulaiDetik = 0; // bagian file detak yang mulai diputar

	private AudioStreamPlayer _langkah;
	private AudioStreamPlayer _detak;
	private float _jedaLangkah;
	private float _sisaDetak;

	public override void _Ready()
	{
		ProcessMode = ProcessModeEnum.Always;
		AddToGroup("suara");

		_langkah = new AudioStreamPlayer { Stream = SuaraLangkah, VolumeDb = VolumeLangkah };
		_detak = new AudioStreamPlayer { Stream = SuaraDetak, VolumeDb = -6 };
		AddChild(_langkah);
		AddChild(_detak);

		var musik = GetNodeOrNull<Musik>("/root/Musik");
		if (musik == null) GD.Print("SUARA: autoload Musik tidak ada");
		else if (musik.LaguGame == null) GD.Print("SUARA: Lagu Game di Musik.tscn masih kosong");
		else
		{
			musik.Mainkan(musik.LaguGame);
			GD.Print("SUARA: BGM game = ", musik.LaguGame.ResourcePath);
		}

		GD.Print("SUARA: ambil=", SuaraAmbil != null, " benar=", SuaraBenar != null,
			" salah=", SuaraSalah != null, " menang=", JingleMenang != null,
			" kalah=", JingleKalah != null);
	}

	public override void _Process(double delta)
	{
		// detak berhenti sendiri kalau HUD tidak memanggil lagi
		_sisaDetak -= (float)delta;
		if (_detak.Playing && (_sisaDetak <= 0 || GetTree().Paused)) _detak.Stop();

		bool jalan = !GetTree().Paused
			&& (Input.IsPhysicalKeyPressed(Key.W) || Input.IsPhysicalKeyPressed(Key.A)
			|| Input.IsPhysicalKeyPressed(Key.S) || Input.IsPhysicalKeyPressed(Key.D)
			|| Input.IsPhysicalKeyPressed(Key.Up) || Input.IsPhysicalKeyPressed(Key.Down)
			|| Input.IsPhysicalKeyPressed(Key.Left) || Input.IsPhysicalKeyPressed(Key.Right));

		if (!jalan)
		{
			_langkah.Stop();
			_jedaLangkah = 0;
			return;
		}

		_jedaLangkah -= (float)delta;
		if (_jedaLangkah > 0 || _langkah.Playing || SuaraLangkah == null) return;

		_langkah.Play();
		_jedaLangkah = Input.IsPhysicalKeyPressed(Key.Shift) ? JedaLari : JedaJalan;
	}

	public void Ambil() => Putar(SuaraAmbil);
	public void Benar() => Putar(SuaraBenar);
	public void Salah() => Putar(SuaraSalah);
	public void Detak()
	{
		_sisaDetak = 1.2f;
		if (!_detak.Playing && SuaraDetak != null) _detak.Play(DetakMulaiDetik);
	}
	public void Menang() => Putar(JingleMenang);
	public void Kalah() => Putar(JingleKalah);

	private void Putar(AudioStream s)
	{
		if (s == null) return;
		var p = new AudioStreamPlayer { Stream = s };
		AddChild(p);
		p.Finished += p.QueueFree;
		p.Play();
	}
}

using Godot;

public partial class TombolAnimasi : Button
{
	[Export] public AudioStream SuaraSorot;
	[Export] public AudioStream SuaraKlik;

	private AudioStreamPlayer _pemutar;
	private AudioStreamPlayer _pemutarKlik;

	public override void _Ready()
	{
		_pemutar = new AudioStreamPlayer { Stream = SuaraSorot, VolumeDb = -10 };
		AddChild(_pemutar);

		_pemutarKlik = new AudioStreamPlayer { Stream = SuaraKlik, VolumeDb = -6 };
		AddChild(_pemutarKlik);

		MouseEntered += () => { Skala(1.04f); _pemutar.Play(); };
		MouseExited += () => Skala(1.0f);
		Pressed += () => _pemutarKlik.Play();
	}

	private void Skala(float nilai)
	{
		PivotOffset = Size / 2;
		CreateTween().TweenProperty(this, "scale", new Vector2(nilai, nilai), 0.12);
	}
}

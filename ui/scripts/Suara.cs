using Godot;

public partial class Suara : Node
{
	[Export] public AudioStream SuaraAmbil;
	[Export] public AudioStream SuaraBenar;
	[Export] public AudioStream SuaraSalah;

	public override void _Ready() => AddToGroup("suara");

	public void Ambil() => Putar(SuaraAmbil);
	public void Benar() => Putar(SuaraBenar);
	public void Salah() => Putar(SuaraSalah);

	private void Putar(AudioStream s)
	{
		var p = new AudioStreamPlayer { Stream = s };
		AddChild(p);
		p.Finished += p.QueueFree;
		p.Play();
	}
}

"""Fleet-wide exposure and contact episodes, sampled once per simulated second."""
class Tracking:
    def __init__(self):
        self.first = {}
        self.lost = set()
        self.tracked = set()
        self.ever_visible = set()
        self.samples = self.visible_samples = 0
        self.lost_count = self.reacquired = 0
        self.delays = []
        self.events = []

    def record(self, second, drones):
        visible=set().union(*(d.sensor_visible for d in drones))
        hits=set().union(*(d.sensor_hits for d in drones))
        self.ever_visible.update(visible)
        self.visible_samples+=len(visible)
        self.samples+=1
        for idx in sorted(self.tracked-visible):
            self.events.append(dict(time=second,id=idx,kind='lost'))
            self.lost_count+=1
            self.lost.add(idx)
        self.tracked.intersection_update(visible)
        for idx in sorted(hits):
            if idx not in self.first:
                self.first[idx]=second
                self.events.append(dict(time=second,id=idx,kind='first_contact'))
            elif idx in self.lost:
                self.reacquired+=1
                delay=second-self.first[idx]
                self.delays.append(delay)
                self.events.append(dict(time=second,id=idx,kind='reacquired',since_first_s=delay))
            self.lost.discard(idx)
            self.tracked.add(idx)

    def metrics(self,count):
        visible=self.visible_samples*100/(self.samples*count) if self.samples else None
        return dict(first_contacts=len(self.first),redetections=self.reacquired,lost_contacts=self.lost_count,
                    redetection_delay_s=round(sum(self.delays)/len(self.delays),2) if self.delays else None,
                    visible_person_time_pct=round(visible,2) if visible is not None else None,
                    unseen_person_time_pct=round(100-visible,2) if visible is not None else None,
                    ever_visible_pct=round(100*len(self.ever_visible)/count,2) if self.samples else None)

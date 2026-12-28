// Local visibility rays against one assembled actor or architectural site, in metres.
#include <algorithm>
#include <atomic>
#include <cmath>
#include <thread>
#include <vector>

namespace {
using Vec = float __attribute__((ext_vector_type(3)));
struct Point { float x, y, z; operator Vec() const { return {x,y,z}; } };
struct Face { int a, b, c; };
struct Triangle { Vec origin, u, v, centre; int joint; };
struct Node { Vec low, high; int begin, end, left, right, axis; };
struct Ray { Vec origin, dir, inverse; float distance; int joint = -1; };

float dot(Vec a, Vec b) { Vec p = a*b; return p.x+p.y+p.z; }
Vec cross(Vec a, Vec b) { return a.yzx*b.zxy-a.zxy*b.yzx; }

struct Tree {
    std::vector<Triangle> triangles;
    std::vector<Node> nodes;
    float epsilon;

    int split(int begin, int end) {
        const int index = nodes.size();
        nodes.emplace_back();
        Vec lo = triangles[begin].origin, hi = lo;
        for (int i=begin; i<end; ++i) {
            const auto& t = triangles[i];
            for (Vec p : {t.origin, t.origin+t.u, t.origin+t.v}) {
                lo = p < lo ? p : lo;
                hi = p > hi ? p : hi;
            }
        }
        Node n{lo,hi,begin,end,-1,-1,0};
        if (end-begin > 6) {
            const Vec span = hi-lo;
            const int axis = span.x > span.y ? (span.x > span.z ? 0 : 2) : (span.y > span.z ? 1 : 2);
            int middle = (begin+end)/2;
            auto first = triangles.begin();
            std::nth_element(first+begin,first+middle,first+end,[axis](const Triangle& a,const Triangle& b){
                return a.centre[axis] < b.centre[axis];
            });
            n.axis = axis;
            n.left = split(begin,middle);
            n.right = split(middle,end);
        }
        nodes[index] = n;
        return index;
    }

    void trace(int index, Ray& ray) const {
        // Reject the originating surface, including tiny mismatches along sewn edges.
        const float bias = epsilon;
        const auto& node = nodes[index];
        Vec a = (node.low-ray.origin)*ray.inverse, b = (node.high-ray.origin)*ray.inverse;
        Vec lo = a<b ? a:b, hi = a>b ? a:b;
        float near = std::max(std::max(lo.x,lo.y),std::max(lo.z,bias));
        float far = std::min(std::min(hi.x,hi.y),std::min(hi.z,ray.distance));
        if (near>far) return;
        if (node.left >= 0) {
            bool reverse = ray.dir[node.axis] < 0;
            trace(reverse ? node.right : node.left,ray);
            trace(reverse ? node.left : node.right,ray);
            return;
        }
        for (int i=node.begin; i<node.end; ++i) {
            const auto& t = triangles[i];
            Vec p = cross(ray.dir,t.v), delta = ray.origin-t.origin;
            float det = dot(t.u,p);
            if (std::abs(det)<1.e-13f) continue;
            float u = dot(delta,p)/det;
            if (u<0 || u>1) continue;
            Vec q = cross(delta,t.u);
            float v = dot(ray.dir,q)/det;
            if (v<0 || u+v>1) continue;
            float d = dot(t.v,q)/det;
            if (d>bias && d<ray.distance) {
                ray.distance = d;
                ray.joint = t.joint;
            }
        }
    }
};

float falloff(float distance, float radius) {
    float t = std::min(distance/radius,1.f);
    return (1.f-t)*(1.f-t)*(1.f+2.f*t);
}
} // namespace

extern "C" void integrate(int count, const Point* positions, const Point* normals, const int* joints,
                          int faceCount, const Face* faces, float* result, int architecture) {
    Tree tree;
    tree.epsilon = architecture ? .002f : .00032f;
    tree.triangles.reserve(faceCount);
    for (int i=0; i<faceCount; ++i) {
        auto [a,b,c] = faces[i];
        Vec p = positions[a], u = Vec(positions[b])-p, v = Vec(positions[c])-p;
        int joint = architecture ? 0 : (joints[b]==joints[c] ? joints[b] : joints[a]);
        tree.triangles.push_back({p,u,v,p+(u+v)/3.f,joint});
    }
    tree.split(0,faceCount);

    // Shared Fibonacci quadrature gives coincident seam vertices the same rays.
    constexpr int samples = 36;
    Vec dirs[samples], inverses[samples];
    for (int i=0; i<samples; ++i) {
        float z = (2.f*i+1)/samples-1.f, r = std::sqrt(1.f-z*z), angle = i*2.39996323f+.37f;
        dirs[i] = Vec{r*std::cos(angle),r*std::sin(angle),z};
        inverses[i] = 1.f/dirs[i];
    }
    std::atomic<int> cursor{0};
    auto worker = [&]{
        for (int start=cursor.fetch_add(256); start<count; start=cursor.fetch_add(256)) {
            for (int k=start; k<std::min(start+256,count); ++k) {
                float blocked[2]{}, total[2]{}, cosine[samples];
                for (int i=0; i<samples; ++i) {
                    cosine[i] = dot(normals[k],dirs[i]);
                    total[cosine[i]<0] += std::abs(cosine[i]);
                }
                for (int side=0; side<2; ++side) {
                    for (int i=0; i<samples; ++i) {
                        float weight = side ? -cosine[i] : cosine[i];
                        if (weight<.045f) continue;
                        // Stop once the reverse side cannot lower the minimum.
                        if (side && blocked[1]*total[0] >= blocked[0]*total[1]) break;
                        Ray ray{positions[k],dirs[i],inverses[i],architecture ? 1.7f : .16f};
                        tree.trace(0,ray);
                        if (ray.joint < 0) continue;
                        float d = ray.distance;
                        float shade;
                        if (architecture) {
                            // Keep some bounced light even under deep eaves.
                            shade = .26f*falloff(d,.1f)+.28f*falloff(d,.45f)+.2f*falloff(d,1.7f);
                        } else {
                            // Only a light contact tint may follow independently moving parts.
                            shade = ray.joint==joints[k]
                                ? .37f*falloff(d,.018f)+.43f*falloff(d,.095f)+.2f*falloff(d,.16f)
                                : .35f*falloff(d,.018f)+.18f*falloff(d,.095f);
                        }
                        blocked[side] += weight*shade;
                    }
                }
                // Double-sided hems, hair ribbons and linings have no reliable winding.
                float front = blocked[0]/std::max(.001f,total[0]);
                float back = blocked[1]/std::max(.001f,total[1]);
                float reverseWeight = architecture ? .48f : .86f;
                result[k] = reverseWeight*std::min(front,back)+(1.f-reverseWeight)*front;
            }
        }
    };
    std::thread one(worker), two(worker);
    worker();
    one.join();
    two.join();

    // Denoise along short edges, not across loose layers or hard creases.
    std::vector<float> sum(count), weights(count);
    auto edge = [&](int a, int b) {
        Vec delta = Vec(positions[a])-Vec(positions[b]);
        float weight = std::max(0.f,dot(normals[a],normals[b])) / (1.f+dot(delta,delta)*(architecture ? 204.f : 40000.f));
        sum[a] += result[b]*weight;
        sum[b] += result[a]*weight;
        weights[a] += weight;
        weights[b] += weight;
    };
    for (int i=0; i<faceCount; ++i) {
        auto [a,b,c] = faces[i];
        if (a>=count || b>=count || c>=count) continue; // blocker-only instances
        edge(a,b); edge(b,c); edge(c,a);
    }
    for (int i=0; i<count; ++i) result[i] = (6.f*result[i]+sum[i])/(6.f+weights[i]);
}
